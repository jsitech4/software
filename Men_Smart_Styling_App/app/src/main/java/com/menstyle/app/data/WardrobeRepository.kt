package com.menstyle.app.data

import androidx.room.withTransaction
import com.menstyle.app.domain.GarmentDraft
import com.menstyle.app.domain.WardrobeValidation
import kotlinx.coroutines.flow.Flow
import java.util.UUID

/** Offline source of truth for editable personal garments and their private media references. */
class WardrobeRepository(private val database: MenStyleDatabase) {
    private val dao = database.wardrobe()
    private val core = database.core()
    val activeGarments: Flow<List<GarmentEntity>> = dao.activeGarments()
    val deletedGarments: Flow<List<GarmentEntity>> = dao.deletedGarments()
    val profile: Flow<ProfileEntity?> = dao.profile()
    val stylePreferences: Flow<StylePreferencesEntity?> = dao.preferences()
    val generatedOutfits: Flow<List<OutfitEntity>> = dao.generatedOutfits()
    val generatedFavorites: Flow<List<UserFavoriteEntity>> = core.favorites("GENERATED_OUTFIT")

    suspend fun initializeLocalProfile() {
        dao.upsertProfile(ProfileEntity())
        dao.upsertPreferences(StylePreferencesEntity())
    }
    suspend fun saveStylePreferences(favouriteColors: String, avoidedColors: String, preferredFits: String, workplaceRules: String) {
        dao.upsertPreferences(StylePreferencesEntity(favoriteColors = favouriteColors.trim(), avoidedColors = avoidedColors.trim(), preferredFits = preferredFits.trim(), workplaceRules = workplaceRules.trim(), updatedAt = System.currentTimeMillis()))
    }
    suspend fun resetStylePreferences() = dao.upsertPreferences(StylePreferencesEntity())

    suspend fun saveGarment(draft: GarmentDraft): String {
        WardrobeValidation.validate(draft)
        val id = draft.id ?: UUID.randomUUID().toString()
        val now = System.currentTimeMillis()
        database.withTransaction {
            val existing = dao.garmentById(id)
            dao.upsertGarment(
                GarmentEntity(
                    id = id,
                    name = draft.name.trim(),
                    category = draft.category.name,
                    primaryColor = draft.colour.trim(),
                    availability = draft.availability,
                    brand = draft.brand.trim().ifBlank { null },
                    sizeLabel = draft.sizeLabel.trim().ifBlank { null },
                    imagePath = existing?.imagePath,
                    fabric = draft.fabric.trim(),
                    pattern = draft.pattern.trim(),
                    fit = draft.fit.trim(),
                    condition = draft.condition,
                    tailoringNotes = draft.tailoringNotes.trim(),
                    purchaseCostMinor = existing?.purchaseCostMinor,
                    purchaseDate = existing?.purchaseDate,
                    createdAt = existing?.createdAt ?: now,
                    updatedAt = now,
                    deletedAt = null
                )
            )
            core.garmentColor(GarmentColorEntity(id + ":primary", id, draft.colour.trim(), "", 1.0))
            core.availability(GarmentAvailabilityEntity(id + ":current", id, draft.availability, now, null, "Set from wardrobe editor", now))
            if (draft.tailoringNotes.isNotBlank()) {
                core.tailoring(TailoringTaskEntity(id + ":notes", id, "ALTERATION_NOTES", "OPEN", null, draft.tailoringNotes.trim(), now))
            }
        }
        return id
    }

    fun images(garmentId: String): Flow<List<GarmentImageEntity>> = dao.images(garmentId)

    suspend fun attachImage(garmentId: String, localPath: String): Boolean {
        val garment = dao.garmentById(garmentId) ?: return false
        val order = dao.imagesNow(garmentId).size
        database.withTransaction {
            dao.upsertImage(GarmentImageEntity(UUID.randomUUID().toString(), garmentId, localPath, order))
            dao.upsertGarment(garment.copy(imagePath = garment.imagePath ?: localPath, updatedAt = System.currentTimeMillis()))
        }
        return true
    }

    suspend fun softDelete(id: String) = dao.softDelete(id, System.currentTimeMillis())
    suspend fun restore(id: String) = dao.restore(id, System.currentTimeMillis())

    /** Permanently removes DB rows and returns only app-managed paths for safe file cleanup. */
    suspend fun purge(id: String): List<String> {
        val paths = dao.imagesNow(id).map { it.localPath }
        database.withTransaction {
            dao.deleteImages(id)
            dao.purgeGarment(id)
        }
        return paths
    }

    suspend fun saveMeasurements(label: String, chest: Double?, waist: Double?, inseam: Double?) {
        require(label.trim().length >= 2) { "Give this measurement profile a label." }
        listOf(chest, waist, inseam).filterNotNull().forEach { require(it in 20.0..250.0) { "Measurements must be in centimetres." } }
        core.measurement(MeasurementsEntity("local-profile:" + label.trim().lowercase(), "local-profile", label.trim(), chest, waist, inseam))
    }

    /** Durable outfit linkage for later generation/planning; personal IDs are never copied as catalogue IDs. */
    suspend fun savePersonalOutfit(name: String, garmentIdsBySlot: Map<String, String>): String {
        require(name.trim().isNotEmpty()) { "An outfit needs a name." }
        require(garmentIdsBySlot.isNotEmpty()) { "An outfit needs at least one personal garment." }
        val outfitId = UUID.randomUUID().toString()
        database.withTransaction {
            dao.upsertOutfit(OutfitEntity(outfitId, name.trim(), "PERSONAL_WARDROBE"))
            garmentIdsBySlot.forEach { (slot, garmentId) ->
                dao.upsertOutfitPiece(OutfitPieceEntity(outfitId, slot, garmentId = garmentId))
            }
        }
        return outfitId
    }

    /** Persists generator output as stable IDs, never serialised display text. */
    suspend fun saveGeneratedOutfit(
        name: String,
        source: String,
        garmentIdsBySlot: Map<String, String>,
        catalogueOutfitId: String?
    ): String {
        require(name.isNotBlank()) { "A generated outfit needs a name." }
        require(catalogueOutfitId != null || garmentIdsBySlot.isNotEmpty()) { "A generated outfit needs persisted garment references." }
        val id = UUID.randomUUID().toString()
        database.withTransaction {
            dao.upsertOutfit(OutfitEntity(id, name.trim(), source))
            garmentIdsBySlot.toSortedMap().forEach { (slot, garmentId) ->
                dao.upsertOutfitPiece(OutfitPieceEntity(id, slot, garmentId = garmentId))
            }
            catalogueOutfitId?.let { dao.upsertOutfitPiece(OutfitPieceEntity(id, "catalogue_outfit", catalogueGarmentId = it)) }
        }
        return id
    }

    suspend fun duplicateGeneratedOutfit(outfit: OutfitEntity): String {
        val pieces = dao.outfitPiecesNow(outfit.id)
        return saveGeneratedOutfit(
            name = "${outfit.name} copy", source = outfit.source,
            garmentIdsBySlot = pieces.mapNotNull { piece -> piece.garmentId?.let { piece.slot to it } }.toMap(),
            catalogueOutfitId = pieces.firstOrNull { it.slot == "catalogue_outfit" }?.catalogueGarmentId
        )
    }

    suspend fun generatedOutfitPieces(outfitId: String): List<OutfitPieceEntity> = dao.outfitPiecesNow(outfitId)

    suspend fun setGeneratedFavorite(outfitId: String, favorite: Boolean) {
        if (favorite) core.favorite(UserFavoriteEntity("generated:$outfitId", "GENERATED_OUTFIT", outfitId))
        else core.removeFavorite("GENERATED_OUTFIT", outfitId)
    }
}
