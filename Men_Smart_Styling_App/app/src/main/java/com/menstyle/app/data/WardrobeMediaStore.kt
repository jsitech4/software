package com.menstyle.app.data

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
import androidx.core.content.FileProvider
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File
import java.io.FileOutputStream
import java.util.UUID

data class PendingCameraPhoto(val uri: Uri, val file: File)

/** Copies selected/captured images into filesDir so access does not depend on an external URI grant. */
class WardrobeMediaStore(private val context: Context) {
    private val directory: File = File(context.filesDir, "wardrobe-images").also { it.mkdirs() }

    fun createCameraDestination(): PendingCameraPhoto {
        val file = File(directory, "capture-" + UUID.randomUUID() + ".jpg")
        return PendingCameraPhoto(FileProvider.getUriForFile(context, context.packageName + ".fileprovider", file), file)
    }

    suspend fun importPhoto(source: Uri): String = withContext(Dispatchers.IO) {
        context.contentResolver.openInputStream(source).use { input ->
            requireNotNull(input) { "The selected photo could not be opened." }
            val bytes = input.readBytes()
            persistScaled(bytes)
        }
    }

    suspend fun importCaptured(file: File): String = withContext(Dispatchers.IO) {
        require(file.exists() && file.length() > 0L) { "No camera image was saved." }
        val path = persistScaled(file.readBytes())
        file.delete()
        path
    }

    suspend fun deleteIfManaged(path: String) = withContext(Dispatchers.IO) {
        val file = File(path)
        val root = directory.canonicalFile
        if (file.canonicalFile.parentFile == root) file.delete()
    }

    private fun persistScaled(bytes: ByteArray): String {
        val options = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        BitmapFactory.decodeByteArray(bytes, 0, bytes.size, options)
        require(options.outWidth > 0 && options.outHeight > 0) { "The selected file is not a supported image." }
        val sample = sampleSize(options.outWidth, options.outHeight, 1600)
        val bitmap = BitmapFactory.decodeByteArray(bytes, 0, bytes.size, BitmapFactory.Options().apply { inSampleSize = sample })
            ?: error("The selected image could not be decoded.")
        val destination = File(directory, "wardrobe-" + UUID.randomUUID() + ".jpg")
        FileOutputStream(destination).use { bitmap.compress(Bitmap.CompressFormat.JPEG, 88, it) }
        bitmap.recycle()
        return destination.absolutePath
    }

    private fun sampleSize(width: Int, height: Int, maxSide: Int): Int {
        var sample = 1
        while (width / sample > maxSide || height / sample > maxSide) sample *= 2
        return sample
    }
}
