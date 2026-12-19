package com.menstyle.app.domain

import org.junit.Assert.assertFalse
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class StylingEngineTest {
    private val engine = StylingEngine()

    @Test fun `navy suit white shirt burgundy tie is approved`() {
        val result = engine.validate(OutfitDefinition("navy", "Navy executive", "White shirt", "Navy trousers", "Dark brown Oxfords", "Dark brown belt", "Burgundy tie", "Meeting", false, true), StylingMode.PROFESSIONAL, true)
        assertTrue(result.approved)
    }

    @Test fun `jeans are rejected under strict professional rule`() {
        val result = engine.validate(OutfitDefinition("denim", "Friday", "Navy polo", "Dark denim", "White sneakers", "Dark brown belt", null, "Office", true, false), StylingMode.PROFESSIONAL, true)
        assertFalse(result.approved)
        assertTrue(result.reasons.any { it.contains("Jeans") })
    }

    @Test fun `forest green white charcoal brown outfit is approved`() {
        val result = engine.validate(OutfitDefinition("forest", "Forest", "White shirt and forest-green sweater", "Charcoal trousers", "Dark brown Oxfords", "Dark brown belt", null, "Office", false, false), StylingMode.PROFESSIONAL, true)
        assertTrue(result.approved)
    }

    @Test fun `polo with a tie is a hard garment conflict with an alternative`() {
        val result = engine.validate(
            OutfitDefinition("polo-tie", "Incorrect polo", "Navy polo shirt", "Stone chinos", "White sneakers", "Brown belt", "Red tie", "Casual Friday"),
            StylingMode.SMART_CREATIVE,
            false
        )
        assertFalse(result.approved)
        assertTrue(result.hardViolations.any { it.code == "POLO_TIE_CONFLICT" })
        assertTrue(result.alternatives.any { it.contains("dress shirt", true) })
    }

    @Test fun `mismatched leather belt and shoes are rejected`() {
        val result = engine.validate(
            OutfitDefinition("mismatch", "Mismatch", "White Oxford shirt", "Charcoal trousers", "Black Oxfords", "Brown leather belt", null, "Office"),
            StylingMode.PROFESSIONAL,
            true
        )
        assertFalse(result.approved)
        assertTrue(result.hardViolations.any { it.code == "BELT_SHOE_MISMATCH" })
    }

    @Test fun `creative mode calls statement patterns a preference not a prohibition`() {
        val look = OutfitDefinition(
            id = "creative", name = "Creative dinner", shirt = "Patterned dress shirt", trousers = "Black trousers",
            shoes = "Black loafers", belt = "Black belt", tie = "Bold patterned tie", occasion = "Dinner",
            pattern = "Bold geometric", tiePattern = "Large stripe", accessories = "Watch"
        )
        val creative = engine.validate(look, StylingMode.SMART_CREATIVE, false)
        val professional = engine.validate(look, StylingMode.PROFESSIONAL, false)
        assertTrue(creative.approved)
        assertTrue(creative.preferences.any { it.code == "COMPETING_PATTERNS" })
        assertFalse(professional.approved)
        assertTrue(professional.hardViolations.any { it.code == "COMPETING_PATTERNS" })
    }

    @Test fun `custom restrictions are deterministic and explain their rejection`() {
        val result = engine.validate(
            StylingRequest(
                OutfitDefinition("custom", "Casual", "White polo", "Dark jeans", "White sneakers", "Brown belt", occasion = "Client pitch", includesJeans = true, primaryColor = "Burgundy"),
                StylingMode.PROFESSIONAL,
                DressCodeRestrictions(prohibitsJeans = true, prohibitsSneakers = true, requiresJacket = true, allowedPrimaryColors = setOf("Navy"))
            )
        )
        assertFalse(result.approved)
        assertTrue(result.hardViolations.map { it.code }.containsAll(setOf("JEANS_PROHIBITED", "SNEAKERS_PROHIBITED", "JACKET_REQUIRED")))
        assertTrue(result.hardViolations.any { it.code == "COLOUR_RESTRICTED" })
    }

    @Test fun `approved score is a transparent deterministic rubric`() {
        val result = engine.validate(
            OutfitDefinition("score", "Navy suit", "White dress shirt", "Charcoal trousers", "Black Oxfords", "Black belt", "Navy tie", "Meeting", false, true, accessories = "Watch", collectionId = "formal"),
            StylingMode.PROFESSIONAL,
            true
        )
        assertTrue(result.approved)
        assertEquals(100, result.score)
        assertEquals(100, result.breakdown.total)
    }
}
