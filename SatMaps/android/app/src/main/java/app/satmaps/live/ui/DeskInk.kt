package app.satmaps.live.ui

import androidx.compose.material3.darkColorScheme
import androidx.compose.ui.graphics.Color

/** One palette for the night desk. Screens read these. They do not declare their own hex. */
internal object DeskInk {
    val bg = Color(0xFF0E1114)
    val ink = Color(0xFFE6E2D6)
    val hairline = Color(0xFF2A2E33)
    val up = Color(0xFF8FCB9B)
    val down = Color(0xFFE07A70)
    val accent = Color(0xFF3D7EFF)
    val amber = Color(0xFFC4A15A)

    fun scheme() = darkColorScheme(
        primary = ink,
        onPrimary = bg,
        primaryContainer = hairline,
        onPrimaryContainer = ink,
        secondary = ink,
        onSecondary = bg,
        secondaryContainer = hairline,
        onSecondaryContainer = ink,
        tertiary = ink,
        onTertiary = bg,
        tertiaryContainer = hairline,
        onTertiaryContainer = ink,
        error = down,
        onError = bg,
        errorContainer = hairline,
        onErrorContainer = down,
        background = bg,
        onBackground = ink,
        surface = bg,
        onSurface = ink,
        surfaceVariant = hairline,
        onSurfaceVariant = ink,
        outline = hairline,
        outlineVariant = hairline,
        scrim = bg,
        inverseSurface = ink,
        inverseOnSurface = bg,
        inversePrimary = ink,
        surfaceTint = bg,
    )
}
