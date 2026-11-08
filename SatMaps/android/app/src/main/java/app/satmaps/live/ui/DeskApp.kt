package app.satmaps.live.ui

import android.content.Context
import android.net.Uri
import android.provider.OpenableColumns
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.role
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.material3.minimumInteractiveComponentSize
import app.satmaps.live.auth.DhanAuthClient
import app.satmaps.live.auth.KeystoreTokenStore
import app.satmaps.live.bundle.LocalBundleStore
import app.satmaps.live.core.FeedHealth
import app.satmaps.live.core.INDEX_TILES
import app.satmaps.live.core.phaseWords
import app.satmaps.live.core.sessionPhase
import app.satmaps.live.feed.DhanLiveBook
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

@Composable
fun DeskApp(context: Context, activity: ComponentActivity) {
    val store = remember { KeystoreTokenStore(context) }
    val bundleStore = remember { LocalBundleStore(context) }
    val book = remember { DhanLiveBook(context.filesDir) }
    val auth = remember { DhanAuthClient() }
    val scope = rememberCoroutineScope()

    var token by remember { mutableStateOf(store.read()) }
    var bundle by remember { mutableStateOf<app.satmaps.live.core.DeskBundle?>(null) }
    var plansReady by remember { mutableStateOf(false) }
    var holidays by remember { mutableStateOf(emptySet<String>()) }
    var tab by remember { mutableStateOf(0) }
    var importError by remember { mutableStateOf<String?>(null) }
    val revision by book.revisions.collectAsState()

    LaunchedEffect(Unit) {
        val loaded = withContext(Dispatchers.IO) {
            bundleStore.holidayDates() to bundleStore.load()
        }
        holidays = loaded.first
        bundle = loaded.second
        plansReady = true
    }
    LaunchedEffect(token?.expiryEpochMs) {
        val current = token ?: return@LaunchedEffect
        val leftMs = current.expiryEpochMs - System.currentTimeMillis()
        if (leftMs <= 0L || leftMs >= 20L * 3_600_000L) return@LaunchedEffect
        try {
            val renewed = auth.renew(current)
            store.write(renewed)
            token = renewed
        } catch (_: Exception) {
            // The current token stays until it actually expires.
        }
    }
    val liveToken = token?.takeIf { it.expiryEpochMs > System.currentTimeMillis() }
    val symbols = remember(bundle, liveToken) {
        buildList {
            bundle?.plans.orEmpty().forEach { add(it.subject) }
            add("NIFTY")
            INDEX_TILES.forEach { (_, names) -> addAll(names) }
        }.filter { it.isNotBlank() }.distinct()
    }
    DisposableEffect(liveToken, symbols) {
        val current = liveToken
        if (current != null) book.start(current, symbols)
        onDispose {
            if (current != null) book.stop()
        }
    }

    val importLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.OpenMultipleDocuments(),
    ) { uris ->
        if (uris.isEmpty()) return@rememberLauncherForActivityResult
        scope.launch {
            val named = withContext(Dispatchers.IO) { readNamed(activity, uris) }
            if (named.isEmpty()) {
                importError = "Import failed"
                return@launch
            }
            try {
                bundle = bundleStore.import(named)
                importError = null
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                importError = e.message ?: "Import failed"
            }
        }
    }

    MaterialTheme(colorScheme = DeskInk.scheme(), shapes = deskShapes()) {
        Surface(
            modifier = Modifier
                .fillMaxSize()
                .windowInsetsPadding(WindowInsets.safeDrawing),
            color = DeskInk.bg,
            contentColor = DeskInk.ink,
            tonalElevation = 0.dp,
            shadowElevation = 0.dp,
        ) {
            Column(Modifier.fillMaxSize().background(DeskInk.bg)) {
                val shown = bundle
                if (shown?.stale == true) {
                    Text(
                        text = shown.staleReason?.takeIf { it.isNotBlank() } ?: "Plans are old",
                        modifier = Modifier
                            .fillMaxWidth()
                            .background(DeskInk.amber)
                            .padding(horizontal = 12.dp, vertical = 6.dp),
                        color = DeskInk.bg,
                    )
                }
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 12.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    SessionClock(holidays, plansReady)
                    Spacer(Modifier.width(16.dp))
                    FeedChip(book)
                    Spacer(Modifier.weight(1f))
                    TextButton(
                        onClick = {
                            importLauncher.launch(arrayOf("application/json", "*/*"))
                        },
                        modifier = Modifier.defaultMinSize(minWidth = 48.dp, minHeight = 48.dp),
                        shape = RoundedCornerShape(2.dp),
                        colors = ButtonDefaults.textButtonColors(contentColor = DeskInk.ink),
                    ) {
                        Text("Import")
                    }
                }
                if (importError != null) {
                    Text(
                        importError.orEmpty(),
                        color = DeskInk.down,
                        modifier = Modifier.padding(horizontal = 12.dp, vertical = 4.dp),
                    )
                }
                Row(Modifier.padding(horizontal = 12.dp)) {
                    DeskTab("Pulse", selected = tab == 0) { tab = 0 }
                    DeskTab("Plans", selected = tab == 1) { tab = 1 }
                }
                Box(
                    Modifier
                        .fillMaxWidth()
                        .height(1.dp)
                        .background(DeskInk.hairline),
                )
                Box(Modifier.weight(1f).fillMaxWidth()) {
                    if (!plansReady) {
                        Text(
                            "Reading plans",
                            color = DeskInk.ink,
                            modifier = Modifier.padding(12.dp),
                        )
                    } else if (tab == 0) {
                        PulseScreen(bundle, book, revision)
                    } else {
                        PlansScreen(bundle?.plans.orEmpty(), book, revision)
                    }
                }
            }
        }
    }
}

@Composable
private fun SessionClock(holidays: Set<String>, ready: Boolean) {
    var now by remember { mutableStateOf(System.currentTimeMillis()) }
    LaunchedEffect(ready) {
        if (!ready) return@LaunchedEffect
        while (true) {
            now = System.currentTimeMillis()
            delay(1_000)
        }
    }
    Text(
        text = if (!ready) "Reading plans" else phaseWords(sessionPhase(now, holidays)),
        color = DeskInk.ink,
        fontSize = 16.sp,
    )
}

@Composable
private fun FeedChip(book: DhanLiveBook) {
    var health by remember { mutableStateOf(book.healthAt(System.currentTimeMillis())) }
    LaunchedEffect(book) {
        while (true) {
            health = book.healthAt(System.currentTimeMillis())
            delay(1_000)
        }
    }
    Text(
        text = when (health) {
            FeedHealth.LIVE -> "Live"
            FeedHealth.DELAYED -> "Delayed"
            FeedHealth.DOWN -> "Down"
        },
        color = DeskInk.ink,
        fontSize = 16.sp,
    )
}

@Composable
private fun DeskTab(label: String, selected: Boolean, onClick: () -> Unit) {
    Text(
        text = label,
        color = DeskInk.ink,
        fontSize = 16.sp,
        modifier = Modifier
            .minimumInteractiveComponentSize()
            .defaultMinSize(minWidth = 48.dp, minHeight = 48.dp)
            .semantics {
                role = Role.Tab
                this.selected = selected
            }
            .clickable(onClick = onClick)
            .drawBehind {
                if (!selected) return@drawBehind
                val stroke = 2.dp.toPx()
                drawRect(
                    color = DeskInk.ink,
                    topLeft = Offset(0f, size.height - stroke),
                    size = Size(size.width, stroke),
                )
            }
            .padding(horizontal = 12.dp),
    )
}

private fun deskShapes() = Shapes(
    extraSmall = RoundedCornerShape(2.dp),
    small = RoundedCornerShape(2.dp),
    medium = RoundedCornerShape(2.dp),
    large = RoundedCornerShape(2.dp),
    extraLarge = RoundedCornerShape(2.dp),
)

private fun readNamed(activity: ComponentActivity, uris: List<Uri>): Map<String, String> {
    val named = linkedMapOf<String, String>()
    for (uri in uris) {
        val text = readUtf8(activity, uri) ?: continue
        val base = displayName(activity, uri)
        var key = base
        var n = 2
        while (named.containsKey(key)) {
            key = "$base ($n)"
            n += 1
        }
        named[key] = text
    }
    return named
}

private fun displayName(activity: ComponentActivity, uri: Uri): String {
    return try {
        activity.contentResolver.query(
            uri,
            arrayOf(OpenableColumns.DISPLAY_NAME),
            null,
            null,
            null,
        )?.use { cursor ->
            if (!cursor.moveToFirst()) return@use null
            val index = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
            if (index < 0) null else cursor.getString(index)?.takeIf { it.isNotBlank() }
        } ?: "plans.json"
    } catch (e: CancellationException) {
        throw e
    } catch (_: Exception) {
        "plans.json"
    }
}

private fun readUtf8(activity: ComponentActivity, uri: Uri): String? {
    return try {
        activity.contentResolver.openInputStream(uri)?.use { input ->
            input.bufferedReader(Charsets.UTF_8).readText()
        }
    } catch (e: CancellationException) {
        throw e
    } catch (_: Exception) {
        null
    }
}
