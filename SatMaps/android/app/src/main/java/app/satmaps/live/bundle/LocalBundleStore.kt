package app.satmaps.live.bundle

import android.content.Context
import app.satmaps.live.core.DeskBundle
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File
import java.io.IOException

class LocalBundleStore(private val context: Context) {
    suspend fun import(
        namedTexts: Map<String, String>,
        nowEpochMs: Long = System.currentTimeMillis(),
    ): DeskBundle = withContext(Dispatchers.IO) {
        val dir = bundleDir()
        dir.mkdirs()
        for ((name, text) in namedTexts) {
            File(dir, safeBundleFileName(name)).writeText(text, Charsets.UTF_8)
        }
        readCached(nowEpochMs)
    }

    fun holidayDates(): Set<String> = readHolidays()

    suspend fun load(nowEpochMs: Long = System.currentTimeMillis()): DeskBundle =
        withContext(Dispatchers.IO) { readCached(nowEpochMs) }

    private fun bundleDir(): File = File(context.filesDir, "bundle")

    private fun readCached(nowEpochMs: Long): DeskBundle {
        val files = bundleDir().listFiles()
            ?.filter { it.isFile && it.name.endsWith(".json") }
            ?.associate { it.name to it.readText(Charsets.UTF_8) }
            .orEmpty()
        if (files.isEmpty()) return emptyBundle()
        return try {
            parseBundle(files, nowEpochMs, readHolidays())
        } catch (_: Exception) {
            emptyBundle().copy(staleReason = "Plans file could not be read")
        }
    }

    private fun readHolidays(): Set<String> {
        return try {
            context.assets.open("nse_holidays.json").bufferedReader(Charsets.UTF_8).use { reader ->
                readHolidayDates(reader.readText())
            }
        } catch (_: IOException) {
            emptySet()
        }
    }
}

private fun emptyBundle(): DeskBundle = DeskBundle(
    session = null,
    regimeState = null,
    daysSinceFlush = null,
    breadthPct = null,
    exitMode = null,
    profileName = null,
    plans = emptyList(),
    stale = true,
    staleReason = "No session date",
)

private fun safeBundleFileName(raw: String): String {
    val base = raw.replace('\\', '/').substringAfterLast('/').trim()
    val cleaned = buildString(base.length) {
        for (ch in base) {
            if (ch.isLetterOrDigit() || ch == '.' || ch == '_' || ch == '-') append(ch) else append('_')
        }
    }
    if (cleaned.isEmpty() || cleaned == "." || cleaned == ".." || cleaned.contains("..")) return "file.json"
    return cleaned
}
