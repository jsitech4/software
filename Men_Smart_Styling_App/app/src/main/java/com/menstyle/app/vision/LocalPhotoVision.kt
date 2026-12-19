package com.menstyle.app.vision

import android.content.Context
import android.graphics.BitmapFactory
import android.net.Uri
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlin.math.max
import kotlin.math.min

/**
 * Pixel-derived, on-device colour analysis.  This is deliberately not called AI or garment
 * recognition: this build does not include a maintained, licensed classification model.
 */
data class LocalPhotoAnalysis(
    val colourName: String?,
    val colourHex: String?,
    val confidencePercent: Int,
    val foregroundCoveragePercent: Int,
    val sampledPixels: Int,
    val backgroundSimplified: Boolean,
    val categoryStatus: String = "No on-device garment model is installed. Choose the category manually."
)

object PixelColourAnalyzer {
    fun analyse(pixels: IntArray): LocalPhotoAnalysis {
        if (pixels.isEmpty()) return emptyResult()
        val foreground = pixels.filterNot(::isLikelyPlainBackground)
        if (foreground.isEmpty()) return emptyResult(sampled = pixels.size, simplified = true)
        val buckets = IntArray(12)
        val usable = foreground.map { rgb ->
            val hsv = hsv(rgb)
            val bucket = when {
                hsv.s < 0.12f -> 10 // neutral colours need value grouping instead of hue
                hsv.h < 15f || hsv.h >= 345f -> 0
                hsv.h < 45f -> 1
                hsv.h < 70f -> 2
                hsv.h < 170f -> 3
                hsv.h < 200f -> 4
                hsv.h < 260f -> 5
                hsv.h < 290f -> 6
                hsv.h < 345f -> 7
                else -> 0
            }
            buckets[bucket]++
            hsv
        }
        val dominantBucket = buckets.indices.maxByOrNull { buckets[it] } ?: 0
        val dominant = foreground.filter { rgb -> bucketFor(rgb) == dominantBucket }
        val representative = dominant.ifEmpty { foreground }.let(::average)
        val confidence = ((dominant.size * 100f) / foreground.size).toInt().coerceIn(0, 100)
        return LocalPhotoAnalysis(
            colourName = canonicalName(representative),
            colourHex = "#%06X".format(0xFFFFFF and representative),
            confidencePercent = confidence,
            foregroundCoveragePercent = ((foreground.size * 100f) / pixels.size).toInt().coerceIn(0, 100),
            sampledPixels = pixels.size,
            backgroundSimplified = foreground.size != pixels.size
        )
    }

    private fun emptyResult(sampled: Int = 0, simplified: Boolean = false) = LocalPhotoAnalysis(
        colourName = null, colourHex = null, confidencePercent = 0, foregroundCoveragePercent = 0,
        sampledPixels = sampled, backgroundSimplified = simplified,
        categoryStatus = "No reliable garment colour was visible. Choose colour and category manually."
    )

    private fun bucketFor(rgb: Int): Int {
        val hsv = hsv(rgb)
        return when {
            hsv.s < 0.12f -> 10
            hsv.h < 15f || hsv.h >= 345f -> 0
            hsv.h < 45f -> 1
            hsv.h < 70f -> 2
            hsv.h < 170f -> 3
            hsv.h < 200f -> 4
            hsv.h < 260f -> 5
            hsv.h < 290f -> 6
            hsv.h < 345f -> 7
            else -> 0
        }
    }

    private fun isLikelyPlainBackground(rgb: Int): Boolean {
        val hsv = hsv(rgb)
        return hsv.s < 0.10f && hsv.v > 0.90f
    }

    private fun average(colours: List<Int>): Int {
        val r = colours.map { it shr 16 and 0xFF }.average().toInt()
        val g = colours.map { it shr 8 and 0xFF }.average().toInt()
        val b = colours.map { it and 0xFF }.average().toInt()
        return r shl 16 or (g shl 8) or b
    }

    private data class Hsv(val h: Float, val s: Float, val v: Float)
    private fun hsv(rgb: Int): Hsv {
        val r = (rgb shr 16 and 0xFF) / 255f; val g = (rgb shr 8 and 0xFF) / 255f; val b = (rgb and 0xFF) / 255f
        val high = max(r, max(g, b)); val low = min(r, min(g, b)); val delta = high - low
        val hue = when {
            delta == 0f -> 0f
            high == r -> 60f * (((g - b) / delta) % 6f)
            high == g -> 60f * (((b - r) / delta) + 2f)
            else -> 60f * (((r - g) / delta) + 4f)
        }.let { if (it < 0f) it + 360f else it }
        return Hsv(hue, if (high == 0f) 0f else delta / high, high)
    }

    private fun canonicalName(rgb: Int): String {
        val hsv = hsv(rgb)
        if (hsv.v < .16f) return "Black"
        if (hsv.s < .12f) return when { hsv.v > .84f -> "White"; hsv.v > .56f -> "Grey"; else -> "Charcoal" }
        return when {
            hsv.h < 15f || hsv.h >= 345f -> if (hsv.v < .5f) "Burgundy" else "Red"
            hsv.h < 45f -> if (hsv.v < .55f) "Brown" else "Tan"
            hsv.h < 70f -> "Olive"
            hsv.h < 170f -> "Green"
            hsv.h < 200f -> "Teal"
            hsv.h < 260f -> if (hsv.v < .48f) "Navy" else "Blue"
            hsv.h < 290f -> "Purple"
            else -> "Burgundy"
        }
    }
}

class LocalPhotoVisionAnalyzer(private val context: Context) {
    suspend fun analyse(uri: Uri): LocalPhotoAnalysis = withContext(Dispatchers.IO) {
        val options = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        context.contentResolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it, null, options) }
        require(options.outWidth > 0 && options.outHeight > 0) { "The selected photo could not be decoded." }
        var sample = 1
        while (options.outWidth / sample > 512 || options.outHeight / sample > 512) sample *= 2
        val bitmap = context.contentResolver.openInputStream(uri)?.use {
            BitmapFactory.decodeStream(it, null, BitmapFactory.Options().apply { inSampleSize = sample })
        } ?: throw IllegalArgumentException("The selected photo could not be decoded.")
        try {
            val pixels = IntArray(bitmap.width * bitmap.height)
            bitmap.getPixels(pixels, 0, bitmap.width, 0, 0, bitmap.width, bitmap.height)
            PixelColourAnalyzer.analyse(pixels)
        } finally { bitmap.recycle() }
    }
}

/** Cloud adapters must require explicit consent and a configured provider; no request is made by default. */
interface OptionalVisionProvider {
    suspend fun assessWithConsent(image: ByteArray, uploadConsent: Boolean): CloudVisionResult
}

sealed interface CloudVisionResult {
    data object Unavailable : CloudVisionResult
    data object ConsentRequired : CloudVisionResult
    data class Failed(val message: String) : CloudVisionResult
}

class UnconfiguredVisionProvider : OptionalVisionProvider {
    override suspend fun assessWithConsent(image: ByteArray, uploadConsent: Boolean): CloudVisionResult =
        if (uploadConsent) CloudVisionResult.Unavailable else CloudVisionResult.ConsentRequired
}
