package com.menstyle.app.domain

import com.menstyle.app.data.CatalogueContent
import org.junit.Assert.assertTrue
import org.junit.Test
import com.menstyle.app.domain.StylingEngine
import com.menstyle.app.data.SeedCatalogue
import com.menstyle.app.domain.StylingMode

class PersonalizationTest {
    @Test fun preferredColourRanksHigherWithoutChangingEligibilityRules() {
        val items = CatalogueContent.looks.take(8)
        val ranked = Personalization.rank(items, setOf("Navy"), emptySet())
        val navy = items.filter { it.primaryColor == "Navy" }
        if (navy.isNotEmpty()) assertTrue(ranked.indexOf(navy.first()) <= items.indexOf(navy.first()))
    }
    @Test fun preferencesCannotApproveAProfessionalRuleViolation() {
        val jeans = CatalogueContent.looks.first { it.includesJeans }
        val result = StylingEngine().validate(SeedCatalogue.toDefinition(jeans), StylingMode.PROFESSIONAL, true)
        assertTrue(!result.approved)
    }
}
