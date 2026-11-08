package app.satmaps.live.ui

import android.graphics.Bitmap
import androidx.activity.ComponentActivity
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Text
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.test.captureToImage
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.unit.dp
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import app.satmaps.live.core.DeskBundle
import app.satmaps.live.core.PlanCard
import app.satmaps.live.feed.DhanLiveBook
import java.io.File
import java.io.FileOutputStream
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class DeskShots {
    @get:Rule
    val rule = createAndroidComposeRule<ComponentActivity>()

    @Test
    fun pulse() {
        val book = DhanLiveBook(InstrumentationRegistry.getInstrumentation().targetContext.filesDir)
        rule.setContent {
            Box(Modifier.fillMaxSize().background(Color(0xFF0E1114))) {
                PulseScreen(sample(false, null), book, 1)
            }
        }
        rule.waitForIdle()
        shot("02-pulse")
    }

    @Test
    fun plans() {
        val book = DhanLiveBook(InstrumentationRegistry.getInstrumentation().targetContext.filesDir)
        val stale = sample(true, "Plans are from 2026-10-30")
        rule.setContent {
            Column(Modifier.fillMaxSize().background(Color(0xFF0E1114))) {
                Text(
                    stale.staleReason ?: "",
                    modifier = Modifier.fillMaxWidth().background(Color(0xFFC4A15A)).padding(12.dp, 6.dp),
                    color = Color(0xFF0E1114),
                )
                PlansScreen(stale.plans, book, 1)
            }
        }
        rule.waitForIdle()
        shot("03-plans")
    }

    private fun sample(stale: Boolean, reason: String?) = DeskBundle(
        session = if (stale) "2026-10-30" else "2026-11-02",
        regimeState = "RECOVERY",
        daysSinceFlush = 4,
        breadthPct = 22.8,
        exitMode = "CHOPPY",
        profileName = "ULTRA_HIGH",
        plans = listOf(
            PlanCard("IGIL", "EARNINGS_REACTION", "dEP", "ARMED", 420.65, 372.04, null, 420.65, "HISTORICALLY_STUDIED", "PILOT", 7),
            PlanCard("SAMPLE", "IPO_WINDOW", "base", "TRIGGERED", 100.0, 90.0, null, 100.0, "EXPERIMENTAL", "PILOT", 10),
        ),
        stale = stale,
        staleReason = reason,
    )

    private fun shot(name: String) {
        val bmp = rule.onRoot().captureToImage().asAndroidBitmap()
        val dir = File(InstrumentationRegistry.getInstrumentation().targetContext.getExternalFilesDir(null), "shots")
        dir.mkdirs()
        FileOutputStream(File(dir, "$name.png")).use { bmp.compress(Bitmap.CompressFormat.PNG, 100, it) }
        bmp.recycle()
    }
}
