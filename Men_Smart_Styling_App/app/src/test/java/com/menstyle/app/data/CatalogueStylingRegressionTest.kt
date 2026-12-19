package com.menstyle.app.data

import com.menstyle.app.domain.StylingEngine
import com.menstyle.app.domain.StylingMode
import org.junit.Assert.assertTrue
import org.junit.Test

class CatalogueStylingRegressionTest {
    private val engine = StylingEngine()

    @Test fun everyPublishedLookPassesItsDeclaredOfflineStylingContext() {
        val rejected = CatalogueContent.looks.map { item ->
            val professional = item.collectionId in setOf("formal", "office", "occasion")
            item to engine.validate(
                SeedCatalogue.toDefinition(item),
                if (professional) StylingMode.PROFESSIONAL else StylingMode.SMART_CREATIVE,
                professional
            )
        }.filterNot { it.second.approved }
        assertTrue(
            "Declared catalogue looks rejected: " + rejected.joinToString { it.first.id + "=" + it.second.reasons.joinToString() },
            rejected.isEmpty()
        )
    }

    @Test fun catalogueExercisesThePrimaryGarmentAndOccasionFamilies() {
        val text = CatalogueContent.looks.joinToString(" ") { it.name + " " + it.shirt + " " + it.trousers + " " + it.shoes + " " + it.belt + " " + it.accessories }.lowercase()
        listOf("suit", "shirt", "tie", "sweater", "chinos", "polo", "jeans", "blazer", "traditional", "oxford", "belt", "watch", "socks", "cufflinks", "pocket square").forEach {
            assertTrue("Missing catalogue family: " + it, text.contains(it))
        }
    }
}
