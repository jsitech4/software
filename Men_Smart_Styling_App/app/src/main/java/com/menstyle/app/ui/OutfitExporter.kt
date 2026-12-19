package com.menstyle.app.ui

import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import androidx.core.content.FileProvider
import com.menstyle.app.data.GarmentEntity
import com.menstyle.app.domain.GeneratedOutfit
import java.io.File
import java.io.FileOutputStream

/** Writes an actual local PNG made from the selected exact catalogue asset or owned garment photos. */
object OutfitExporter {
    fun share(context: Context, outfit: GeneratedOutfit, garments: List<GarmentEntity>) {
        val file = export(context, outfit, garments)
        val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", file)
        context.startActivity(Intent.createChooser(Intent(Intent.ACTION_SEND).apply {
            type = "image/png"
            putExtra(Intent.EXTRA_STREAM, uri)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }, "Share outfit board"))
    }

    fun export(context: Context, outfit: GeneratedOutfit, garments: List<GarmentEntity>): File {
        val bitmap = if (outfit.catalogueOutfitId != null) catalogueBitmap(context, outfit.catalogueOutfitId)
        else personalBoard(outfit, garments)
        val directory = File(context.filesDir, "outfit-exports").apply { mkdirs() }
        val output = File(directory, "${outfit.stableKey.hashCode().toUInt().toString(16)}.png")
        FileOutputStream(output).use { bitmap.compress(Bitmap.CompressFormat.PNG, 100, it) }
        return output
    }

    private fun catalogueBitmap(context: Context, outfitId: String): Bitmap {
        val id = context.resources.getIdentifier("${outfitId.replace('-', '_')}_realistic", "drawable", context.packageName)
        require(id != 0) { "This catalogue outfit has no exact local image to export." }
        return requireNotNull(BitmapFactory.decodeResource(context.resources, id)) { "Could not read the local outfit image." }
    }

    private fun personalBoard(outfit: GeneratedOutfit, garments: List<GarmentEntity>): Bitmap {
        val selected = outfit.garmentIdsBySlot.values.mapNotNull { id -> garments.firstOrNull { it.id == id } }
        val photos = selected.mapNotNull { it.imagePath?.let(BitmapFactory::decodeFile) }
        require(photos.isNotEmpty()) { "Add at least one private garment photo before exporting this outfit board." }
        val board = Bitmap.createBitmap(1200, 1600, Bitmap.Config.ARGB_8888)
        val canvas = Canvas(board)
        canvas.drawColor(Color.rgb(243, 240, 234))
        val paint = Paint(Paint.ANTI_ALIAS_FLAG)
        photos.take(4).forEachIndexed { index, photo ->
            val left = if (index % 2 == 0) 40 else 620
            val top = 60 + (index / 2) * 730
            canvas.drawBitmap(photo, null, android.graphics.Rect(left, top, left + 540, top + 650), paint)
        }
        return board
    }
}
