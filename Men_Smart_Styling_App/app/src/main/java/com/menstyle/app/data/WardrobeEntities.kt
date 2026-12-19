package com.menstyle.app.data

import androidx.room.Dao
import androidx.room.Entity
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.PrimaryKey
import androidx.room.Query
import kotlinx.coroutines.flow.Flow

@Entity(tableName = "profiles")
data class ProfileEntity(
    @PrimaryKey val id: String = "local-profile",
    val displayName: String = "",
    val defaultMode: String = "PROFESSIONAL",
    val localCurrency: String = "NGN",
    val createdAt: Long = System.currentTimeMillis(),
    val updatedAt: Long = System.currentTimeMillis()
)

@Entity(tableName = "style_preferences")
data class StylePreferencesEntity(
    @PrimaryKey val profileId: String = "local-profile",
    val favoriteColors: String = "[]",
    val avoidedColors: String = "[]",
    val preferredFits: String = "",
    val workplaceRules: String = "[]",
    val updatedAt: Long = System.currentTimeMillis()
)

@Entity(tableName = "garments")
data class GarmentEntity(
    @PrimaryKey val id: String,
    val name: String,
    val category: String,
    val primaryColor: String,
    val availability: String = "CLEAN",
    val brand: String? = null,
    val sizeLabel: String? = null,
    val imagePath: String? = null,
    val fabric: String = "",
    val pattern: String = "",
    val fit: String = "",
    val condition: String = "GOOD",
    val tailoringNotes: String = "",
    val purchaseCostMinor: Long? = null,
    val purchaseDate: Long? = null,
    val createdAt: Long = System.currentTimeMillis(),
    val updatedAt: Long = System.currentTimeMillis(),
    val deletedAt: Long? = null
)

@Entity(tableName = "garment_images", indices = [androidx.room.Index("garmentId")])
data class GarmentImageEntity(
    @PrimaryKey val id: String,
    val garmentId: String,
    val localPath: String,
    val sortOrder: Int = 0,
    val createdAt: Long = System.currentTimeMillis()
)

@Entity(tableName = "care_tasks", indices = [androidx.room.Index("garmentId")])
data class CareTaskEntity(
    @PrimaryKey val id: String,
    val garmentId: String,
    val taskType: String,
    val status: String = "OPEN",
    val dueAt: Long? = null,
    val notes: String = "",
    val createdAt: Long = System.currentTimeMillis(),
    val updatedAt: Long = System.currentTimeMillis()
)

@Entity(tableName = "outfits")
data class OutfitEntity(
    @PrimaryKey val id: String,
    val name: String,
    val source: String,
    val createdAt: Long = System.currentTimeMillis(),
    val updatedAt: Long = System.currentTimeMillis(),
    val deletedAt: Long? = null
)

@Entity(tableName = "outfit_pieces", primaryKeys = ["outfitId", "slot"])
data class OutfitPieceEntity(
    val outfitId: String,
    val slot: String,
    val garmentId: String? = null,
    val catalogueGarmentId: String? = null,
    val createdAt: Long = System.currentTimeMillis()
)

@Dao
interface WardrobeDao {
    @Query("SELECT * FROM garments WHERE deletedAt IS NULL ORDER BY updatedAt DESC")
    fun activeGarments(): Flow<List<GarmentEntity>>
    @Query("SELECT * FROM garments WHERE deletedAt IS NULL ORDER BY updatedAt DESC") suspend fun activeGarmentsNow(): List<GarmentEntity>
    @Query("SELECT * FROM garments WHERE deletedAt IS NOT NULL ORDER BY deletedAt DESC")
    fun deletedGarments(): Flow<List<GarmentEntity>>
    @Query("SELECT * FROM garments WHERE id = :id LIMIT 1")
    suspend fun garmentById(id: String): GarmentEntity?
    @Query("SELECT * FROM garment_images WHERE garmentId = :garmentId ORDER BY sortOrder")
    fun images(garmentId: String): Flow<List<GarmentImageEntity>>
    @Query("SELECT * FROM garment_images WHERE garmentId = :garmentId ORDER BY sortOrder")
    suspend fun imagesNow(garmentId: String): List<GarmentImageEntity>
    @Query("SELECT * FROM care_tasks ORDER BY CASE WHEN status = 'OPEN' THEN 0 ELSE 1 END, dueAt, updatedAt DESC")
    fun careTasks(): Flow<List<CareTaskEntity>>
    @Query("SELECT * FROM care_tasks WHERE garmentId = :garmentId AND status = 'OPEN' ORDER BY updatedAt DESC")
    suspend fun openCareTasks(garmentId: String): List<CareTaskEntity>
    @Query("SELECT * FROM care_tasks WHERE id = :id LIMIT 1")
    suspend fun careTaskById(id: String): CareTaskEntity?
    @Query("SELECT * FROM outfits WHERE source LIKE 'GENERATED_%' AND deletedAt IS NULL ORDER BY updatedAt DESC")
    fun generatedOutfits(): Flow<List<OutfitEntity>>
    @Query("SELECT * FROM outfit_pieces WHERE outfitId = :outfitId ORDER BY slot")
    suspend fun outfitPiecesNow(outfitId: String): List<OutfitPieceEntity>
    @Query("DELETE FROM outfit_pieces WHERE outfitId = :outfitId")
    suspend fun deleteOutfitPieces(outfitId: String)

    @Query("SELECT * FROM profiles WHERE id = :id")
    fun profile(id: String = "local-profile"): Flow<ProfileEntity?>
    @Query("SELECT * FROM style_preferences WHERE profileId = :profileId LIMIT 1")
    fun preferences(profileId: String = "local-profile"): Flow<StylePreferencesEntity?>

    @Insert(onConflict = OnConflictStrategy.REPLACE) suspend fun upsertProfile(profile: ProfileEntity)
    @Insert(onConflict = OnConflictStrategy.REPLACE) suspend fun upsertPreferences(preferences: StylePreferencesEntity)
    @Insert(onConflict = OnConflictStrategy.REPLACE) suspend fun upsertGarment(garment: GarmentEntity)
    @Insert(onConflict = OnConflictStrategy.REPLACE) suspend fun upsertImage(image: GarmentImageEntity)
    @Insert(onConflict = OnConflictStrategy.REPLACE) suspend fun upsertCareTask(task: CareTaskEntity)
    @Insert(onConflict = OnConflictStrategy.REPLACE) suspend fun upsertOutfit(outfit: OutfitEntity)
    @Insert(onConflict = OnConflictStrategy.REPLACE) suspend fun upsertOutfitPiece(piece: OutfitPieceEntity)
    @Query("UPDATE garments SET deletedAt = :deletedAt, updatedAt = :deletedAt WHERE id = :id")
    suspend fun softDelete(id: String, deletedAt: Long)
    @Query("UPDATE garments SET deletedAt = NULL, updatedAt = :updatedAt WHERE id = :id")
    suspend fun restore(id: String, updatedAt: Long)
    @Query("DELETE FROM garment_images WHERE garmentId = :garmentId")
    suspend fun deleteImages(garmentId: String)
    @Query("DELETE FROM garments WHERE id = :id")
    suspend fun purgeGarment(id: String)
}
