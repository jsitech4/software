package com.menstyle.app.domain

import com.menstyle.app.data.CatalogueOutfitEntity
import com.menstyle.app.data.GarmentEntity

/** A deterministic, offline generator. It publishes only candidates accepted by StylingEngine. */
enum class GenerationSource { CATALOGUE, OWNED_WARDROBE }

data class GenerationRequest(
    val source: GenerationSource,
    val occasion: String = ANY_OCCASION,
    val mode: StylingMode = StylingMode.PROFESSIONAL,
    val strictOffice: Boolean = true,
    val lockedGarmentId: String? = null,
    val weatherCondition: String? = null,
    val temperatureC: Double? = null
) {
    companion object { const val ANY_OCCASION = "Any occasion" }
}

data class GeneratedOutfit(
    val stableKey: String,
    val definition: OutfitDefinition,
    val source: GenerationSource,
    val catalogueOutfitId: String? = null,
    val garmentIdsBySlot: Map<String, String> = emptyMap(),
    val score: Int,
    val reasons: List<String>
)

class OutfitGenerator(private val engine: StylingEngine = StylingEngine()) {
    fun generate(
        catalogue: List<CatalogueOutfitEntity>,
        wardrobe: List<GarmentEntity>,
        request: GenerationRequest
    ): List<GeneratedOutfit> = when (request.source) {
        GenerationSource.CATALOGUE -> catalogueCandidates(catalogue, request)
        GenerationSource.OWNED_WARDROBE -> wardrobeCandidates(wardrobe, request)
    }.filter { weatherSuitable(it.definition, request) }
        .sortedWith(compareByDescending<GeneratedOutfit> { it.score }.thenBy { it.definition.name }).take(MAX_RESULTS)

    /** Finds a replacement without selecting unavailable garments or repeating the current combination. */
    fun rescue(
        catalogue: List<CatalogueOutfitEntity>,
        wardrobe: List<GarmentEntity>,
        request: GenerationRequest,
        currentKey: String?
    ): List<GeneratedOutfit> = generate(catalogue, wardrobe, request.copy(lockedGarmentId = null))
        .filterNot { it.stableKey == currentKey }

    private fun catalogueCandidates(items: List<CatalogueOutfitEntity>, request: GenerationRequest): List<GeneratedOutfit> =
        items.asSequence()
            .filter { it.previewKind == "ORIGINAL_GENERATED_PHOTOREALISTIC_FLATLAY" }
            .filter { occasionMatches(it.occasion, request.occasion) }
            .map { item ->
                val definition = OutfitDefinition(
                    id = item.id, name = item.name, shirt = item.shirt, trousers = item.trousers,
                    shoes = item.shoes, belt = item.belt, tie = item.tie, occasion = item.occasion,
                    includesJeans = item.includesJeans, requiresTie = item.requiresTie,
                    primaryColor = item.primaryColor, secondaryColor = item.secondaryColor,
                    fabric = item.fabric, pattern = item.pattern, accessories = item.accessories,
                    weather = item.weather, collectionId = item.collectionId
                )
                val result = engine.validate(definition, request.mode, request.strictOffice)
                if (!result.approved) null else GeneratedOutfit(
                    stableKey = "catalogue:${item.id}", definition = definition,
                    source = GenerationSource.CATALOGUE, catalogueOutfitId = item.id,
                    score = result.score + if (request.occasion.equals(item.occasion, true)) 3 else 0,
                    reasons = result.reasons
                )
            }.filterNotNull().toList()

    private fun wardrobeCandidates(wardrobe: List<GarmentEntity>, request: GenerationRequest): List<GeneratedOutfit> {
        val ready = wardrobe.filter { it.availability == "CLEAN" && it.condition != "NEEDS_REPAIR" }
        val tops = ready.filter { it.category in TOP_CATEGORIES }
        val bottoms = ready.filter { it.category in BOTTOM_CATEGORIES }
        val footwear = ready.filter { it.category == GarmentCategory.FOOTWEAR.name }
        val belts = ready.filter { it.category == GarmentCategory.ACCESSORY.name && it.name.contains("belt", true) }
        if (tops.isEmpty() || bottoms.isEmpty() || footwear.isEmpty() || belts.isEmpty()) return emptyList()
        return tops.flatMap { top -> bottoms.flatMap { bottom -> footwear.flatMap { shoe -> belts.mapNotNull { belt ->
            val pieces = linkedMapOf("top" to top.id, "bottom" to bottom.id, "footwear" to shoe.id, "belt" to belt.id)
            if (request.lockedGarmentId != null && request.lockedGarmentId !in pieces.values) return@mapNotNull null
            val definition = OutfitDefinition(
                id = "owned:" + pieces.values.joinToString(":"),
                name = "${top.primaryColor} ${top.name} combination",
                shirt = top.name,
                trousers = bottom.name,
                shoes = shoe.name,
                belt = belt.name,
                occasion = if (request.occasion == GenerationRequest.ANY_OCCASION) "Personal wardrobe" else request.occasion,
                includesJeans = bottom.category == GarmentCategory.JEANS.name,
                primaryColor = top.primaryColor,
                secondaryColor = bottom.primaryColor,
                fabric = top.fabric,
                pattern = top.pattern,
                accessories = "Owned garments",
                collectionId = if (bottom.category == GarmentCategory.JEANS.name) "casual" else "office",
                fit = top.fit
            )
            val result = engine.validate(definition, request.mode, request.strictOffice)
            if (!result.approved) null else GeneratedOutfit(
                stableKey = definition.id,
                definition = definition,
                source = GenerationSource.OWNED_WARDROBE,
                garmentIdsBySlot = pieces,
                score = result.score,
                reasons = result.reasons
            )
        } } } }
    }

    private fun occasionMatches(actual: String, selected: String) =
        selected == GenerationRequest.ANY_OCCASION || actual.contains(selected, ignoreCase = true)

    private fun weatherSuitable(outfit: OutfitDefinition, request: GenerationRequest): Boolean {
        val condition = request.weatherCondition ?: return true
        val category = when {
            outfit.shirt.contains("polo", true) -> GarmentCategory.POLO.name
            outfit.shirt.contains("t-shirt", true) || outfit.shirt.contains("t shirt", true) -> GarmentCategory.T_SHIRT.name
            outfit.shirt.contains("knit", true) || outfit.shirt.contains("sweater", true) -> GarmentCategory.KNITWEAR.name
            outfit.shirt.contains("blazer", true) || outfit.shirt.contains("jacket", true) -> GarmentCategory.BLAZER.name
            else -> GarmentCategory.DRESS_SHIRT.name
        }
        return WeatherStyling.assess(condition, request.temperatureC, outfit.fabric, category).suitable
    }

    private companion object {
        const val MAX_RESULTS = 12
        val TOP_CATEGORIES = setOf(
            GarmentCategory.DRESS_SHIRT.name, GarmentCategory.CASUAL_SHIRT.name,
            GarmentCategory.POLO.name, GarmentCategory.T_SHIRT.name,
            GarmentCategory.KNITWEAR.name, GarmentCategory.TRADITIONAL_ATTIRE.name
        )
        val BOTTOM_CATEGORIES = setOf(GarmentCategory.TROUSERS.name, GarmentCategory.CHINOS.name, GarmentCategory.JEANS.name)
    }
}
