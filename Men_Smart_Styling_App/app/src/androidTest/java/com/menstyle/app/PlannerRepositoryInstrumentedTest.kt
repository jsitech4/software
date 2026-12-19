package com.menstyle.app

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.menstyle.app.data.MenStyleDatabase
import com.menstyle.app.data.CatalogueContent
import com.menstyle.app.data.OutfitRepository
import com.menstyle.app.data.PlannerRepository
import com.menstyle.app.data.ReminderSettingsEntity
import com.menstyle.app.data.CareAnalyticsRepository
import com.menstyle.app.data.WardrobeRepository
import com.menstyle.app.domain.GarmentCategory
import com.menstyle.app.domain.GarmentDraft
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.fail
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class PlannerRepositoryInstrumentedTest {
    @Test fun careAvailabilityWearAndShoppingPersistOffline() = runBlocking {
        val context = InstrumentationRegistry.getInstrumentation().targetContext.applicationContext
        val database = MenStyleDatabase.get(context)
        val wardrobe = WardrobeRepository(database)
        val care = CareAnalyticsRepository(database)
        val garmentId = wardrobe.saveGarment(GarmentDraft(name = "Care test shirt", category = GarmentCategory.DRESS_SHIRT, colour = "White", fabric = "Cotton"))
        care.addCare(garmentId, "LAUNDRY", null, "Wash after wear")
        assertEquals("LAUNDRY", wardrobe.activeGarments.first().first { it.id == garmentId }.availability)
        val task = care.careTasks.first().first { it.garmentId == garmentId && it.status == "OPEN" }
        care.completeCare(task.id)
        assertEquals("CLEAN", wardrobe.activeGarments.first().first { it.id == garmentId }.availability)
        care.recordWear(garmentId, "2026-11-20", "Actually worn")
        assertTrue(care.garmentWear.first().any { it.garmentId == garmentId && it.scheduledDateIso == "2026-11-20" })
        care.saveWish("Navy blazer", "BLAZER", 50_000)
        care.saveBudget("Test budget", 100_000)
        assertTrue(care.wishes.first().any { it.name == "Navy blazer" })
        assertTrue(care.budgets.first().any { it.name == "Test budget" })
    }

    @Test fun rejectsLegacyOutfitWithoutAnExactOfflinePhoto() = runBlocking {
        val context = InstrumentationRegistry.getInstrumentation().targetContext.applicationContext
        val database = MenStyleDatabase.get(context)
        val outfits = OutfitRepository(database.outfits())
        outfits.seedIfEmpty()
        val unsupported = CatalogueContent.looks.first { it.previewKind != "ORIGINAL_GENERATED_PHOTOREALISTIC_FLATLAY" }
        val saved = outfits.save(unsupported.id)

        try {
            PlannerRepository(database).assign("2026-12-01", saved.id)
            fail("A visual planner must reject an outfit without an exact local image.")
        } catch (expected: IllegalArgumentException) {
            assertTrue(expected.message.orEmpty().contains("exact offline photo"))
        }
    }

    @Test fun assignmentChecklistSettingsAndRemovalUsePersistedRoomRecords() = runBlocking {
        val context = InstrumentationRegistry.getInstrumentation().targetContext.applicationContext
        val database = MenStyleDatabase.get(context)
        val outfits = OutfitRepository(database.outfits())
        val planner = PlannerRepository(database)
        outfits.seedIfEmpty()
        val saved = outfits.save("executive-suit-navy")
        val date = "2026-11-16"

        planner.assign(date, saved.id)
        assertTrue(planner.schedules.first().any { it.dateIso == date && it.savedOutfitId == saved.id })
        val checklist = planner.checklists.first().filter { it.scheduledDateIso == date }
        assertTrue(checklist.any { it.label.startsWith("Shirt:") })
        assertTrue(checklist.any { it.label.startsWith("Shoes:") })
        planner.setChecklistChecked(checklist.first().id, date, true)
        assertTrue(planner.checklists.first().first { it.id == checklist.first().id }.checked)
        assertNotNull(planner.scheduledLook(date))

        planner.saveReminderSettings(
            ReminderSettingsEntity("local-profile", eveningEnabled = true, eveningMinuteOfDay = 1140, morningEnabled = true, morningMinuteOfDay = 420, weekdaysCsv = "1,2,3,4,5")
        )
        val settings = planner.settings.first()
        assertEquals("1,2,3,4,5", settings?.weekdaysCsv)

        planner.remove(date)
        assertFalse(planner.schedules.first().any { it.dateIso == date })
        assertTrue(planner.checklists.first().none { it.scheduledDateIso == date })
    }
}
