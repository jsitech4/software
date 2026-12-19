package com.menstyle.app.vision

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class PixelColourAnalyzerTest {
    @Test fun derivesNavyFromActualForegroundPixelsAndExcludesPlainBackground() {
        val white = 0xFFFFFFFF.toInt()
        val navy = 0xFF243B64.toInt()
        val result = PixelColourAnalyzer.analyse(intArrayOf(white, white, navy, navy, navy, navy))
        assertEquals("Navy", result.colourName)
        assertEquals(100, result.confidencePercent)
        assertEquals(66, result.foregroundCoveragePercent)
        assertTrue(result.backgroundSimplified)
    }

    @Test fun returnsNoClaimWhenOnlyPlainBackgroundIsVisible() {
        val result = PixelColourAnalyzer.analyse(IntArray(12) { 0xFFFFFFFF.toInt() })
        assertNull(result.colourName)
        assertEquals(0, result.confidencePercent)
        assertFalse(result.categoryStatus.contains("AI", ignoreCase = true))
    }

    @Test fun reportsMeasuredMixedColourDominanceInsteadOfInventingCertainty() {
        val navy = 0xFF243B64.toInt(); val burgundy = 0xFF6F2636.toInt()
        val result = PixelColourAnalyzer.analyse(intArrayOf(navy, navy, navy, burgundy))
        assertEquals("Navy", result.colourName)
        assertEquals(75, result.confidencePercent)
        assertTrue(result.confidencePercent < 100)
    }
}
