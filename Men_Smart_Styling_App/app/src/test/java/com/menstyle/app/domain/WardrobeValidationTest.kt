package com.menstyle.app.domain

import org.junit.Assert.assertThrows
import org.junit.Assert.assertEquals
import org.junit.Test

class WardrobeValidationTest {
    @Test fun validMensGarmentInputIsAccepted() {
        WardrobeValidation.validate(NewGarmentInput("Forest-green sweater", GarmentCategory.KNITWEAR, "Forest green"))
    }
    @Test fun blankNameIsRejectedBeforePersistence() {
        assertThrows(IllegalArgumentException::class.java) { WardrobeValidation.validate(NewGarmentInput(" ", GarmentCategory.FOOTWEAR, "Brown")) }
    }
    @Test fun unsupportedAvailabilityIsRejectedBeforePersistence() {
        assertThrows(IllegalArgumentException::class.java) {
            WardrobeValidation.validate(GarmentDraft(name = "Navy polo", category = GarmentCategory.POLO, colour = "Navy", availability = "SOMEWHERE"))
        }
    }
    @Test fun acceptedGarmentDraftPreservesManualMetadata() {
        val draft = GarmentDraft(name = "White Oxford shirt", category = GarmentCategory.DRESS_SHIRT, colour = "White", fabric = "Cotton", pattern = "Oxford", sizeLabel = "41", fit = "Tailored", tailoringNotes = "Shorten cuffs")
        WardrobeValidation.validate(draft)
        assertEquals("Tailored", draft.fit)
    }
}
