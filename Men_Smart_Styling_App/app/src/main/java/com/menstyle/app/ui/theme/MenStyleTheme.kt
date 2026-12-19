package com.menstyle.app.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

private val Navy = Color(0xFF102A43)
private val Forest = Color(0xFF1B5E45)
private val Cream = Color(0xFFFFFBF4)
private val Charcoal = Color(0xFF1C1D20)
private val Sand = Color(0xFFE8E0D4)

private val LightScheme = lightColorScheme(
    primary = Navy, onPrimary = Color.White, secondary = Forest, onSecondary = Color.White,
    background = Cream, onBackground = Charcoal, surface = Color(0xFFFFFDF9),
    surfaceVariant = Sand, onSurfaceVariant = Color(0xFF3C3C3F), error = Color(0xFFB3261E)
)

private val DarkScheme = darkColorScheme(
    primary = Color(0xFFAFCBEA), onPrimary = Color(0xFF003353), secondary = Color(0xFF8DD8B7),
    onSecondary = Color(0xFF003825), background = Color(0xFF121417), onBackground = Color(0xFFE3E2E6),
    surface = Color(0xFF1A1C20), surfaceVariant = Color(0xFF30363B), onSurfaceVariant = Color(0xFFD5D7DB)
)

@Composable
fun MenStyleTheme(content: @Composable () -> Unit) {
    val scheme = if (androidx.compose.foundation.isSystemInDarkTheme()) DarkScheme else LightScheme
    MaterialTheme(colorScheme = scheme, content = content)
}
