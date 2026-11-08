package app.satmaps.live.ui

import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import app.satmaps.live.core.DeskBundle
import app.satmaps.live.core.INDEX_TILES
import app.satmaps.live.feed.DhanLiveBook
import java.util.Locale
import kotlin.math.roundToLong

@Composable
fun PulseScreen(bundle: DeskBundle?, book: DhanLiveBook, revision: Int) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(12.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        val regime = regimeLine(bundle)
        if (regime != null) {
            Text(regime, color = DeskInk.ink, fontSize = 20.sp)
        }
        val breadth = bundle?.breadthPct
        if (breadth != null) {
            Text("Breadth ${breadthNumber(breadth)}", color = DeskInk.ink, fontSize = 16.sp)
        }
        BoxWithConstraints(Modifier.fillMaxWidth()) {
            val wide = maxWidth >= 840.dp
            if (wide) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    INDEX_TILES.forEach { (label, names) ->
                        IndexTile(label, indexPrice(book, label, names, revision), Modifier.weight(1f))
                    }
                }
            } else {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    INDEX_TILES.chunked(2).forEach { pair ->
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            pair.forEach { (label, names) ->
                                IndexTile(label, indexPrice(book, label, names, revision), Modifier.weight(1f))
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun IndexTile(label: String, price: String, modifier: Modifier) {
    Column(
        modifier = modifier
            .border(1.dp, DeskInk.hairline, RoundedCornerShape(2.dp))
            .padding(8.dp),
    ) {
        Text(label, color = DeskInk.ink, fontSize = 14.sp, maxLines = 1)
        Text(
            price,
            color = DeskInk.ink,
            fontFamily = FontFamily.Monospace,
            fontSize = 22.sp,
            maxLines = 1,
        )
    }
}

private fun regimeLine(bundle: DeskBundle?): String? {
    if (bundle == null) return null
    val state = bundle.regimeState
    val day = bundle.daysSinceFlush
    return when {
        state != null && day != null -> "$state, day $day"
        state != null -> state
        day != null -> "day $day"
        else -> null
    }
}

private fun breadthNumber(value: Double): String {
    val rounded = (value * 100.0).roundToLong() / 100.0
    return if (rounded % 1.0 == 0.0) {
        rounded.toLong().toString()
    } else {
        String.format(Locale.US, "%.2f", rounded)
    }
}

private fun indexPrice(
    book: DhanLiveBook,
    label: String,
    symbols: List<String>,
    revision: Int,
): String {
    if (revision < 0) return "no price"
    val fromAlias = symbols.firstNotNullOfOrNull { book.quote(it)?.ltp }
    val ltp = fromAlias ?: book.quote(label)?.ltp
    return if (ltp == null) "no price" else String.format(Locale.US, "%.2f", ltp)
}
