package com.menstyle.app.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class CatalogueContentTest {
    @Test fun starterCatalogueHasOneHundredAndFiveDistinctCompleteMensLooks() {
        assertEquals(105, CatalogueContent.looks.size)
        assertEquals(105, CatalogueContent.looks.map { it.id }.distinct().size)
        assertTrue(CatalogueContent.validate(CatalogueContent.looks).isEmpty())
    }

    @Test fun catalogueCoversFormalOfficeCasualSmartCasualTraditionalAndOccasionCollections() {
        assertTrue(CatalogueContent.looks.map { it.collectionId }.toSet().containsAll(setOf("formal", "office", "casual", "smart-casual", "traditional", "occasion")))
    }

    @Test fun everyPreviewHasOriginalLocalProvenanceWithPhotorealisticAssetsMappedPrecisely() {
        assertTrue(CatalogueContent.looks.all { it.previewKind in setOf("ORIGINAL_PROGRAMMATIC_FLATLAY", "ORIGINAL_GENERATED_PHOTOREALISTIC_FLATLAY") })
        assertEquals(65, CatalogueContent.looks.count { it.previewKind == "ORIGINAL_GENERATED_PHOTOREALISTIC_FLATLAY" })
    }
}
