package app.satmaps.live.ui

// Attribution-ID: attr-satmaps-live-m1-20261101-001
// Attribution-ID: attr-satmaps-live-apk-20261101-001

import android.os.Bundle
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge(
            statusBarStyle = SystemBarStyle.dark(0xFF0E1114.toInt()),
            navigationBarStyle = SystemBarStyle.dark(0xFF0E1114.toInt()),
        )
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        setContent {
            DeskApp(applicationContext, this@MainActivity)
        }
    }
}
