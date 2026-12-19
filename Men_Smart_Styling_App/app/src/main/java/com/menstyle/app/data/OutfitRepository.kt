package com.menstyle.app.data

import com.menstyle.app.domain.OutfitDefinition
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import java.util.UUID

class OutfitRepository(private val dao: OutfitDao) {
    val catalogue: Flow<List<CatalogueOutfitEntity>> = dao.catalogue().map { looks ->
        // A catalogue card must never claim that an illustration is a garment photograph.
        // The remaining versioned records stay in Room for future photo-pack updates.
        looks.filter { it.previewKind == "ORIGINAL_GENERATED_PHOTOREALISTIC_FLATLAY" }
            .sortedBy { it.name }
    }
    val saved: Flow<List<SavedOutfitEntity>> = dao.saved()
    val schedule: Flow<List<ScheduledOutfitEntity>> = dao.schedule()

    suspend fun seedIfEmpty() {
        // IDs are stable, so replacing bundled records safely upgrades catalogue metadata and
        // preview assets while preserving saved outfits and schedules that reference those IDs.
        dao.insertCatalogue(SeedCatalogue.items)
    }
    suspend fun save(catalogueId: String): SavedOutfitEntity {
        val item = SavedOutfitEntity(UUID.randomUUID().toString(), catalogueId)
        dao.save(item); return item
    }
    suspend fun schedule(dateIso: String, savedId: String) = dao.schedule(ScheduledOutfitEntity(dateIso, savedId))
}

object SeedCatalogue {
    const val minimumLookCount = 100
    val items: List<CatalogueOutfitEntity> = CatalogueContent.looks

    fun toDefinition(entity: CatalogueOutfitEntity) = OutfitDefinition(
        id = entity.id, name = entity.name, shirt = entity.shirt, trousers = entity.trousers,
        shoes = entity.shoes, belt = entity.belt, tie = entity.tie, occasion = entity.occasion,
        includesJeans = entity.includesJeans, requiresTie = entity.requiresTie,
        primaryColor = entity.primaryColor, secondaryColor = entity.secondaryColor,
        fabric = entity.fabric, pattern = entity.pattern, accessories = entity.accessories,
        weather = entity.weather, collectionId = entity.collectionId
    )
}
