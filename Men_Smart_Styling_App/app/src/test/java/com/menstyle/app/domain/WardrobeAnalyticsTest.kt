package com.menstyle.app.domain

import com.menstyle.app.data.GarmentEntity
import com.menstyle.app.data.GarmentWearEventEntity
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class WardrobeAnalyticsTest {
    @Test fun fabricCareGuidanceIsSpecificWhenFabricIsKnown() {
        assertTrue(FabricCareGuidance.forFabric("Merino wool").contains("Wool"))
        assertTrue(FabricCareGuidance.forFabric("Leather").contains("specialist"))
    }

    @Test fun costPerWearUsesOnlyRecordedWearEvents() {
        val garment = GarmentEntity("shirt", "White shirt", "DRESS_SHIRT", "White", purchaseCostMinor = 12_000)
        val insights = WardrobeAnalytics.insights(listOf(garment), listOf(
            GarmentWearEventEntity("one", "shirt", 1L, "2026-11-16"),
            GarmentWearEventEntity("two", "shirt", 2L, "2026-11-17")
        ))
        assertEquals(2, insights.single().wears)
        assertEquals(6_000L, insights.single().costPerWearMinor)
    }

    @Test fun unavailableItemsAreExcludedFromCapsuleAndMissingEssentialsAreRanked() {
        val laundry = GarmentEntity("shirt", "White shirt", "DRESS_SHIRT", "White", availability = "LAUNDRY")
        val trousers = GarmentEntity("trousers", "Charcoal trousers", "TROUSERS", "Charcoal")
        assertTrue(WardrobeAnalytics.capsule(listOf(laundry, trousers)).none { it.id == "shirt" })
        assertTrue(WardrobeAnalytics.essentials(listOf(trousers)).any { it.category == "DRESS_SHIRT" })
    }
}
