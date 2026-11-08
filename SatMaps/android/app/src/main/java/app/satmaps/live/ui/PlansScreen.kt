package app.satmaps.live.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import app.satmaps.live.core.PlanCard
import app.satmaps.live.feed.DhanLiveBook
import java.util.Locale
import kotlin.math.abs
import kotlin.math.roundToLong

@Composable
fun PlansScreen(plans: List<PlanCard>, book: DhanLiveBook, revision: Int) {
    LazyColumn(Modifier.fillMaxSize()) {
        if (plans.isEmpty()) {
            item {
                Text(
                    "No armed plans in this file.",
                    color = DeskInk.ink,
                    modifier = Modifier.padding(12.dp),
                )
            }
            return@LazyColumn
        }
        items(plans, key = { "${it.subject}|${it.lane}|${it.variant}" }) { plan ->
            PlanRow(plan, book, revision)
        }
    }
}

@Composable
private fun PlanRow(plan: PlanCard, book: DhanLiveBook, revision: Int) {
    val ltp = book.quote(plan.subject)?.ltp?.takeIf { revision >= 0 }
    val bar = if (plan.lifecycle == "TRIGGERED") DeskInk.accent else DeskInk.hairline
    Column(Modifier.fillMaxWidth()) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .drawBehind {
                    drawRect(color = bar, size = Size(2.dp.toPx(), size.height))
                }
                .padding(start = 10.dp, end = 8.dp, top = 8.dp, bottom = 8.dp),
        ) {
            Text(
                text = "${plan.subject}   ${plan.lane}   ${plan.variant}   ${plan.lifecycle}",
                color = DeskInk.ink,
                fontSize = 16.sp,
            )
            Text(
                text = priceLine(plan, ltp),
                color = Color.Unspecified,
                fontFamily = FontFamily.Monospace,
                fontSize = 16.sp,
            )
            Text(
                text = plan.maturity,
                color = DeskInk.ink,
                fontSize = 12.sp,
            )
        }
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(1.dp)
                .background(DeskInk.hairline),
        )
    }
}

private fun priceLine(plan: PlanCard, ltp: Double?) = buildAnnotatedString {
    val ltpText = if (ltp == null) "no price" else money(ltp)
    withStyle(SpanStyle(color = DeskInk.ink)) {
        append("entry ${money(plan.entry)}   stop ${money(plan.stop)}   ltp $ltpText")
    }
    val trigger = plan.triggerPrice
    if (ltp != null && trigger != null) {
        val cents = ((ltp - trigger) * 100.0).roundToLong()
        append("   ")
        withStyle(
            SpanStyle(
                color = when {
                    cents > 0L -> DeskInk.up
                    cents < 0L -> DeskInk.down
                    else -> DeskInk.ink
                },
            ),
        ) {
            append(signedMoney(cents))
        }
    }
}

private fun money(value: Double?): String {
    if (value == null) return "none"
    return String.format(Locale.US, "%.2f", value)
}

private fun signedMoney(cents: Long): String {
    val body = String.format(Locale.US, "%.2f", abs(cents) / 100.0)
    return when {
        cents > 0L -> "+$body"
        cents < 0L -> "-$body"
        else -> body
    }
}
