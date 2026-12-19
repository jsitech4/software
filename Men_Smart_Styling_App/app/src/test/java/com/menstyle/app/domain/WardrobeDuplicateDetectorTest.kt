package com.menstyle.app.domain

import com.menstyle.app.data.GarmentEntity
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class WardrobeDuplicateDetectorTest {
    @Test fun sameCategoryAndColourIsAConfirmationHintNotAnAutomaticDeletion() {
        val existing = GarmentEntity("shirt-1", "White Oxford shirt", "DRESS_SHIRT", "White")
        val matches = WardrobeDuplicateDetector.find(
            GarmentDraft(name = "Another white shirt", category = GarmentCategory.DRESS_SHIRT, colour = "White"),
            listOf(existing)
        )
        assertEquals(listOf("shirt-1"), matches.map { it.garmentId })
    }

    @Test fun differentCategoryOrColourDoesNotProduceAFalseDuplicate() {
        val existing = GarmentEntity("shoe-1", "Brown Oxfords", "FOOTWEAR", "Brown")
        val matches = WardrobeDuplicateDetector.find(
            GarmentDraft(name = "Navy Oxford shirt", category = GarmentCategory.DRESS_SHIRT, colour = "Navy"),
            listOf(existing)
        )
        assertTrue(matches.isEmpty())
    }
}
