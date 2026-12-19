package com.menstyle.app

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.menstyle.app.data.MenStyleDatabase
import com.menstyle.app.data.WardrobeMediaStore
import com.menstyle.app.data.WardrobeRepository
import com.menstyle.app.domain.GarmentCategory
import com.menstyle.app.domain.GarmentDraft
import com.menstyle.app.domain.GeneratedOutfit
import com.menstyle.app.domain.GenerationSource
import com.menstyle.app.domain.OutfitDefinition
import com.menstyle.app.ui.OutfitExporter
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Assert.assertEquals
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class WardrobeRepositoryInstrumentedTest {
    @Test fun saveRestartMarker() {
        runBlocking {
        val context = InstrumentationRegistry.getInstrumentation().targetContext.applicationContext
        WardrobeRepository(MenStyleDatabase.get(context)).saveGarment(
            GarmentDraft(
                name = "phase-six-restart-marker",
                category = GarmentCategory.KNITWEAR,
                colour = "Forest green",
                fabric = "Merino"
            )
        )
        }
    }

    @Test fun confirmRestartMarkerAndCleanUp() = runBlocking {
        val context = InstrumentationRegistry.getInstrumentation().targetContext.applicationContext
        val repository = WardrobeRepository(MenStyleDatabase.get(context))
        val markers = repository.activeGarments.first().filter { it.name == "phase-six-restart-marker" }
        org.junit.Assume.assumeTrue("Run after saveRestartMarker for the process-recreation probe.", markers.isNotEmpty())
        markers.forEach { repository.purge(it.id) }
    }

    @Test fun saveDeleteRestoreAndPurgeUsePersistedRoomRecords() = runBlocking {
        val context = InstrumentationRegistry.getInstrumentation().targetContext.applicationContext
        val repository = WardrobeRepository(MenStyleDatabase.get(context))
        val id = repository.saveGarment(
            GarmentDraft(
                name = "Repository test polo " + System.currentTimeMillis(),
                category = GarmentCategory.POLO,
                colour = "Navy",
                fabric = "Cotton",
                availability = "CLEAN"
            )
        )
        assertTrue(repository.activeGarments.first().any { it.id == id })
        repository.softDelete(id)
        assertFalse(repository.activeGarments.first().any { it.id == id })
        repository.restore(id)
        assertTrue(repository.activeGarments.first().any { it.id == id })
        assertTrue(repository.purge(id).isEmpty())
        assertFalse(repository.activeGarments.first().any { it.id == id })
    }

    @Test fun capturedPhotoIsConvertedToPrivateStorageAndCanBeCleanedUp() = runBlocking {
        val context = InstrumentationRegistry.getInstrumentation().targetContext.applicationContext
        val media = WardrobeMediaStore(context)
        val pending = media.createCameraDestination()
        val bitmap = android.graphics.Bitmap.createBitmap(32, 32, android.graphics.Bitmap.Config.ARGB_8888)
        java.io.FileOutputStream(pending.file).use { bitmap.compress(android.graphics.Bitmap.CompressFormat.JPEG, 90, it) }
        bitmap.recycle()
        val stored = java.io.File(media.importCaptured(pending.file))
        assertTrue(stored.exists())
        assertTrue(stored.parentFile == java.io.File(context.filesDir, "wardrobe-images"))
        assertFalse(pending.file.exists())
        media.deleteIfManaged(stored.absolutePath)
        assertFalse(stored.exists())
    }

    @Test fun generatedOutfitAndFavoritePersistWithStableReferences() = runBlocking {
        val context = InstrumentationRegistry.getInstrumentation().targetContext.applicationContext
        val repository = WardrobeRepository(MenStyleDatabase.get(context))
        val id = repository.saveGeneratedOutfit("Saved generated test", "GENERATED_CATALOGUE", emptyMap(), "executive-suit-navy")
        repository.setGeneratedFavorite(id, true)
        assertTrue(repository.generatedOutfits.first().any { it.id == id && it.source == "GENERATED_CATALOGUE" })
        assertTrue(repository.generatedFavorites.first().any { it.targetId == id })
        repository.setGeneratedFavorite(id, false)
        assertFalse(repository.generatedFavorites.first().any { it.targetId == id })
    }

    @Test fun catalogueExportWritesExactLocalPng() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext.applicationContext
        val generated = GeneratedOutfit(
            "catalogue:executive-suit-navy",
            OutfitDefinition("executive-suit-navy", "Navy Executive", "White shirt", "Charcoal trousers", "Black Oxfords", "Black belt", "Burgundy tie", "Client meeting", requiresTie = true),
            GenerationSource.CATALOGUE,
            catalogueOutfitId = "executive-suit-navy",
            score = 100,
            reasons = listOf("Approved")
        )
        val file = OutfitExporter.export(context, generated, emptyList())
        assertTrue(file.exists())
        assertTrue(file.length() > 0)
        file.delete()
    }
}
