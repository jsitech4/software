package com.menstyle.app.domain

import com.menstyle.app.data.CatalogueOutfitEntity
import com.menstyle.app.data.GarmentEntity
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class OutfitGeneratorTest {
    private val generator = OutfitGenerator()
    private val catalogue = listOf(
        CatalogueOutfitEntity("meeting", "Navy suit", "White dress shirt", "Charcoal trousers", "Black Oxfords", "Black leather belt", "Burgundy tie", "Client meeting", false, true, "Navy", "White", accessories = "Watch", collectionId = "formal", previewKind = "ORIGINAL_GENERATED_PHOTOREALISTIC_FLATLAY"),
        CatalogueOutfitEntity("friday", "Navy polo", "Navy polo", "Dark jeans", "White sneakers", "Brown belt", null, "Casual Friday", true, false, "Navy", "White", collectionId = "casual", previewKind = "ORIGINAL_GENERATED_PHOTOREALISTIC_FLATLAY")
    )

    @Test fun `catalogue generation is deterministic and excludes rules failures`() {
        val request = GenerationRequest(GenerationSource.CATALOGUE, "Client meeting", StylingMode.PROFESSIONAL, true)
        val first = generator.generate(catalogue, emptyList(), request)
        val second = generator.generate(catalogue, emptyList(), request)
        assertEquals(listOf("catalogue:meeting"), first.map { it.stableKey })
        assertEquals(first.map { it.stableKey }, second.map { it.stableKey })
        assertTrue(first.all { it.score > 0 && it.definition.requiresTie })
    }

    @Test fun `owned only generation respects availability lock and matching belt`() {
        val garments = listOf(
            garment("shirt", "White dress shirt", GarmentCategory.DRESS_SHIRT, "White"),
            garment("trouser", "Charcoal trousers", GarmentCategory.TROUSERS, "Charcoal"),
            garment("shoe", "Black Oxfords", GarmentCategory.FOOTWEAR, "Black"),
            garment("belt", "Black leather belt", GarmentCategory.ACCESSORY, "Black"),
            garment("laundry", "Navy polo", GarmentCategory.POLO, "Navy", "LAUNDRY")
        )
        val results = generator.generate(emptyList(), garments, GenerationRequest(GenerationSource.OWNED_WARDROBE, lockedGarmentId = "shirt"))
        assertEquals(1, results.size)
        assertTrue(results.single().garmentIdsBySlot.values.contains("shirt"))
        assertFalse(results.single().garmentIdsBySlot.values.contains("laundry"))
        assertTrue(results.single().score > 0)
    }

    @Test fun `rescue returns an alternate approved combination`() {
        val looks = catalogue + CatalogueOutfitEntity("meeting-two", "Charcoal suit", "White dress shirt", "Navy trousers", "Black Derbies", "Black leather belt", "Burgundy tie", "Client meeting", false, true, "Charcoal", "White", accessories = "Watch", collectionId = "formal", previewKind = "ORIGINAL_GENERATED_PHOTOREALISTIC_FLATLAY")
        val results = generator.rescue(looks, emptyList(), GenerationRequest(GenerationSource.CATALOGUE, "Client meeting"), "catalogue:meeting")
        assertEquals(listOf("catalogue:meeting-two"), results.map { it.stableKey })
    }

    @Test fun `saved manual heat excludes warm wool recommendations`() {
        val hotWool = catalogue.first().copy(fabric = "Wool")
        val lightCotton = catalogue.first().copy(id = "summer-meeting", name = "Cotton meeting look", fabric = "Cotton")
        val results = generator.generate(
            listOf(hotWool, lightCotton), emptyList(),
            GenerationRequest(GenerationSource.CATALOGUE, "Client meeting", weatherCondition = "HOT", temperatureC = 33.0)
        )
        assertEquals(listOf("catalogue:summer-meeting"), results.map { it.stableKey })
    }

    private fun garment(id: String, name: String, category: GarmentCategory, colour: String, availability: String = "CLEAN") =
        GarmentEntity(id, name, category.name, colour, availability = availability, fabric = "Cotton", fit = "Tailored")
}
