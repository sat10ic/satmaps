package app.satmaps.live.feed

import app.satmaps.live.core.FeedFrame
import app.satmaps.live.core.FeedHealth
import app.satmaps.live.core.INDEX_TILES
import app.satmaps.live.core.Quote
import app.satmaps.live.core.TokenRecord
import app.satmaps.live.core.feedHealth
import app.satmaps.live.core.reconnectDelayMs
import java.io.File
import java.net.URLEncoder
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import java.util.concurrent.atomic.AtomicReference
import kotlin.coroutines.cancellation.CancellationException
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.Job
import kotlinx.coroutines.cancelChildren
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.launch
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import okio.ByteString
import org.json.JSONArray
import org.json.JSONObject

class DhanLiveBook(
    private val filesDir: File,
    private val http: OkHttpClient = OkHttpClient(),
) {
    private val sockets: OkHttpClient = http.newBuilder()
        .readTimeout(0, TimeUnit.MILLISECONDS)
        .pingInterval(20, TimeUnit.SECONDS)
        .build()
    val health: MutableStateFlow<FeedHealth> = MutableStateFlow(FeedHealth.DOWN)
    val revisions = MutableStateFlow(0)

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private val gate = Any()
    private val generation = AtomicInteger(0)
    private val attempt = AtomicInteger(0)
    private val socketRef = AtomicReference<WebSocket?>(null)
    private val quotes = ConcurrentHashMap<String, Quote>()
    private val pendingClose = ConcurrentHashMap<String, Double>()

    @Volatile private var stopped = true
    @Volatile private var sessionToken: TokenRecord? = null
    @Volatile private var booked: RouteTable? = null
    @Volatile private var lastTickEpochMs: Long? = null

    fun healthAt(nowEpochMs: Long): FeedHealth {
        val open = !stopped && socketRef.get() != null
        return feedHealth(lastTickEpochMs, nowEpochMs, open)
    }

    fun quote(symbol: String): Quote? {
        val table = booked
        if (table != null && symbol in table.aliasToId) {
            val key = table.aliasToSymbol[symbol] ?: return null
            return quotes[key]
        }
        return quotes[symbol.uppercase()]
    }

    fun start(token: TokenRecord, symbols: List<String>) {
        stop()
        val wanted = symbols.toList()
        val gen = synchronized(gate) {
            quotes.clear()
            pendingClose.clear()
            booked = null
            lastTickEpochMs = null
            attempt.set(0)
            health.value = FeedHealth.DOWN
            sessionToken = token
            stopped = false
            generation.incrementAndGet()
        }
        scope.launch {
            while (active(gen)) {
                try {
                    if (booked == null) {
                        val table = loadTable(wanted)
                        synchronized(gate) {
                            if (active(gen)) booked = table
                        }
                    }
                    if (!active(gen)) return@launch
                    awaitSocket(gen)
                } catch (e: CancellationException) {
                    throw e
                } catch (e: Exception) {
                    if (!active(gen)) return@launch
                    health.value = FeedHealth.DOWN
                }
                if (!active(gen)) return@launch
                val n = attempt.get()
                delay(reconnectDelayMs(n))
                if (!active(gen)) return@launch
                attempt.compareAndSet(n, n + 1)
            }
        }
    }

    fun stop() {
        val ws: WebSocket?
        synchronized(gate) {
            stopped = true
            generation.incrementAndGet()
            ws = socketRef.getAndSet(null)
            health.value = FeedHealth.DOWN
        }
        scope.coroutineContext[Job]?.cancelChildren()
        ws?.close(1000, "")
    }

    private fun active(gen: Int): Boolean = !stopped && generation.get() == gen

    private suspend fun awaitSocket(gen: Int) {
        val token = sessionToken ?: return
        if (!active(gen)) return
        val done = CompletableDeferred<Unit>()
        val holder = AtomicReference<WebSocket?>(null)
        val listener = Listener(gen, holder, done)
        val ws = try {
            sockets.newWebSocket(Request.Builder().url(feedUrl(token)).build(), listener)
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            health.value = FeedHealth.DOWN
            return
        }
        holder.set(ws)
        socketRef.set(ws)
        if (!active(gen)) {
            ws.close(1000, "")
            done.complete(Unit)
            return
        }
        try {
            done.await()
        } finally {
            if (socketRef.get() === ws) socketRef.set(null)
            ws.close(1000, "")
        }
    }

    private inner class Listener(
        private val gen: Int,
        private val holder: AtomicReference<WebSocket?>,
        private val done: CompletableDeferred<Unit>,
    ) : WebSocketListener() {
        private val once = AtomicInteger(0)

        @Volatile private var ticks = false

        private fun live(webSocket: WebSocket): Boolean {
            if (!active(gen)) return false
            val held = holder.get()
            return held == null || held === webSocket
        }

        override fun onOpen(webSocket: WebSocket, response: Response) {
            if (!live(webSocket)) return
            ticks = true
            val subs = booked?.subs ?: return
            sendSubs(webSocket, subs)
        }

        override fun onMessage(webSocket: WebSocket, bytes: ByteString) {
            if (!ticks || !live(webSocket)) return
            val frames = FeedParser.parse(bytes.toByteArray())
            if (frames.isEmpty()) return
            val now = System.currentTimeMillis()
            var tick = false
            for (frame in frames) {
                if (applyFrame(gen, frame, now)) tick = true
            }
            if (!tick) return
            attempt.set(0)
            lastTickEpochMs = now
            health.value = feedHealth(lastTickEpochMs, now, true)
        }

        override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
            finish(webSocket)
        }

        override fun onClosed(webSocket: WebSocket, code: Int, reason: String) {
            finish(webSocket)
        }

        private fun finish(webSocket: WebSocket) {
            if (!live(webSocket)) return
            if (!once.compareAndSet(0, 1)) return
            ticks = false
            health.value = FeedHealth.DOWN
            if (socketRef.get() === webSocket) socketRef.set(null)
            done.complete(Unit)
        }
    }

    private fun sendSubs(webSocket: WebSocket, subs: List<Sub>) {
        var start = 0
        while (start < subs.size) {
            val end = minOf(start + 100, subs.size)
            val list = JSONArray()
            for (i in start until end) {
                val sub = subs[i]
                list.put(
                    JSONObject()
                        .put("ExchangeSegment", sub.segment)
                        .put("SecurityId", sub.securityId.toString()),
                )
            }
            webSocket.send(
                JSONObject()
                    .put("RequestCode", 15)
                    .put("InstrumentCount", end - start)
                    .put("InstrumentList", list)
                    .toString(),
            )
            start = end
        }
    }

    private fun applyFrame(gen: Int, frame: FeedFrame, now: Long): Boolean = synchronized(gate) {
        if (!active(gen)) return false
        val symbolsForId = booked?.idToSymbols?.get(frame.securityId) ?: return false
        if (frame.ltp == null && frame.prevClose == null) return false
        var wrote = false
        for (symbol in symbolsForId) {
            val existing = quotes[symbol]
            val ltp = frame.ltp ?: existing?.ltp
            val prev = frame.prevClose ?: existing?.prevClose ?: pendingClose[symbol]
            if (ltp == null) {
                if (prev != null) pendingClose[symbol] = prev
                continue
            }
            pendingClose.remove(symbol)
            quotes[symbol] = Quote(symbol, frame.securityId, ltp, prev, now)
            wrote = true
        }
        if (wrote) revisions.value = revisions.value + 1
        wrote
    }

    private fun loadTable(symbols: List<String>): RouteTable {
        val parsed = parseScripMaster(ensureScrip().readText(Charsets.UTF_8))
        val subs = ArrayList<Sub>()
        val seen = HashSet<String>()
        val idToSymbols = HashMap<Int, MutableList<String>>()
        val aliasToId = HashMap<String, Int>()
        val aliasToSymbol = HashMap<String, String>()
        fun bind(id: Int, symbol: String) {
            val list = idToSymbols.getOrPut(id) { mutableListOf() }
            if (symbol !in list) list.add(symbol)
        }
        fun addSub(segment: String, id: Int) {
            if (seen.add(segment + ":" + id)) subs.add(Sub(segment, id))
        }
        val equitySeen = HashSet<String>()
        for (raw in symbols) {
            val key = raw.trim().uppercase()
            if (key.isEmpty() || !equitySeen.add(key)) continue
            val id = parsed.equity[key] ?: continue
            bind(id, key)
            addSub("NSE_EQ", id)
        }
        for ((label, aliases) in INDEX_TILES) {
            var hit: Pair<String, Int>? = null
            for (alias in aliases) {
                val key = alias.trim().uppercase()
                val id = parsed.index[key] ?: continue
                hit = key to id
                break
            }
            val resolved = hit ?: continue
            aliasToId[label] = resolved.second
            aliasToSymbol[label] = resolved.first
            bind(resolved.second, resolved.first)
            addSub("IDX_I", resolved.second)
        }
        val frozen = HashMap<Int, List<String>>(idToSymbols.size)
        for ((id, list) in idToSymbols) frozen[id] = list.toList()
        return RouteTable(subs, frozen, aliasToId, aliasToSymbol)
    }

    private fun ensureScrip(): File {
        val file = File(filesDir, "scrip_master.csv")
        if (file.isFile && file.length() >= 1000L) return file
        filesDir.mkdirs()
        val request = Request.Builder().url(SCRIP_URL).build()
        http.newCall(request).execute().use { response ->
            if (!response.isSuccessful) error("scrip download failed")
            val body = response.body ?: error("scrip download failed")
            val part = File(filesDir, "scrip_master.csv.part")
            body.byteStream().use { input ->
                part.outputStream().use { output -> input.copyTo(output) }
            }
            if (part.length() < 1000L) {
                part.delete()
                error("scrip download failed")
            }
            if (file.exists()) file.delete()
            if (!part.renameTo(file)) {
                part.copyTo(file, overwrite = true)
                part.delete()
            }
        }
        return file
    }

    private fun feedUrl(token: TokenRecord): String {
        val encToken = URLEncoder.encode(token.accessToken, Charsets.UTF_8.name())
        val encClient = URLEncoder.encode(token.clientId, Charsets.UTF_8.name())
        return "wss://api-feed.dhan.co?version=2&token=$encToken&clientId=$encClient&authType=2"
    }

    private class Sub(val segment: String, val securityId: Int)

    private class RouteTable(
        val subs: List<Sub>,
        val idToSymbols: Map<Int, List<String>>,
        val aliasToId: Map<String, Int>,
        val aliasToSymbol: Map<String, String>,
    )

    private companion object {
        const val SCRIP_URL = "https://images.dhan.co/api-data/api-scrip-master.csv"
    }
}
