package com.menstyle.app.data

import android.content.Context
import androidx.room.Dao
import androidx.room.Database
import androidx.room.Entity
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import androidx.room.Room
import androidx.room.RoomDatabase
import androidx.room.migration.Migration
import androidx.sqlite.db.SupportSQLiteDatabase
import kotlinx.coroutines.flow.Flow

@Entity(tableName = "catalogue_outfits")
data class CatalogueOutfitEntity(
    @androidx.room.PrimaryKey val id: String,
    val name: String,
    val shirt: String,
    val trousers: String,
    val shoes: String,
    val belt: String,
    val tie: String?,
    val occasion: String,
    val includesJeans: Boolean,
    val requiresTie: Boolean,
    val primaryColor: String = "Navy",
    val secondaryColor: String = "White",
    val fabric: String = "Wool",
    val pattern: String = "Plain",
    val accessories: String = "",
    val weather: String = "Mild",
    val collectionId: String = "professional",
    val previewKind: String = "ORIGINAL_PROGRAMMATIC_FLATLAY"
)

@Entity(tableName = "saved_outfits")
data class SavedOutfitEntity(
    @androidx.room.PrimaryKey val id: String,
    val catalogueId: String,
    val createdAt: Long = System.currentTimeMillis()
)

@Entity(tableName = "scheduled_outfits")
data class ScheduledOutfitEntity(
    @androidx.room.PrimaryKey val dateIso: String,
    val savedOutfitId: String,
    val createdAt: Long = System.currentTimeMillis(),
    val updatedAt: Long = System.currentTimeMillis()
)

@Dao
interface OutfitDao {
    @Query("SELECT * FROM catalogue_outfits ORDER BY name") fun catalogue(): Flow<List<CatalogueOutfitEntity>>
    @Query("SELECT COUNT(*) FROM catalogue_outfits") suspend fun catalogueCount(): Int
    @Insert(onConflict = OnConflictStrategy.REPLACE) suspend fun insertCatalogue(items: List<CatalogueOutfitEntity>)
    @Query("SELECT * FROM saved_outfits ORDER BY createdAt DESC") fun saved(): Flow<List<SavedOutfitEntity>>
    @Query("SELECT * FROM saved_outfits WHERE id = :id LIMIT 1") suspend fun savedById(id: String): SavedOutfitEntity?
    @Query("SELECT * FROM catalogue_outfits WHERE id = :id LIMIT 1") suspend fun catalogueById(id: String): CatalogueOutfitEntity?
    @Insert(onConflict = OnConflictStrategy.REPLACE) suspend fun save(outfit: SavedOutfitEntity)
    @Query("SELECT * FROM scheduled_outfits ORDER BY dateIso") fun schedule(): Flow<List<ScheduledOutfitEntity>>
    @Insert(onConflict = OnConflictStrategy.REPLACE) suspend fun schedule(item: ScheduledOutfitEntity)
    @Query("DELETE FROM scheduled_outfits WHERE dateIso = :dateIso") suspend fun removeSchedule(dateIso: String)
}

@Database(
    entities = [
        CatalogueOutfitEntity::class, SavedOutfitEntity::class, ScheduledOutfitEntity::class,
        ProfileEntity::class, StylePreferencesEntity::class, GarmentEntity::class, GarmentImageEntity::class,
        CareTaskEntity::class, OutfitEntity::class, OutfitPieceEntity::class,
        MeasurementsEntity::class, DressCodeRuleEntity::class, GarmentColorEntity::class, GarmentAvailabilityEntity::class,
        TailoringTaskEntity::class, OutfitValidationEntity::class, StylingRuleSetEntity::class, CollectionEntity::class,
        CollectionAssetEntity::class, OccasionEntity::class, CalendarEventEntity::class, ReminderSettingsEntity::class,
        ChecklistItemEntity::class, WearEventEntity::class, GarmentWearEventEntity::class, OutfitFeedbackEntity::class, ShoppingWishEntity::class,
        BudgetEntity::class, PackingTripEntity::class, PackingItemEntity::class, UserFavoriteEntity::class,
        SyncJournalEntity::class, BackupMetadataEntity::class, WeatherSnapshotEntity::class, ContentManifestEntity::class
    ],
    version = 8,
    exportSchema = true
)
abstract class MenStyleDatabase : RoomDatabase() {
    abstract fun outfits(): OutfitDao
    abstract fun wardrobe(): WardrobeDao
    abstract fun core(): CoreDao
    companion object {
        private val MIGRATION_1_2 = object : Migration(1, 2) {
            override fun migrate(db: SupportSQLiteDatabase) {
                db.execSQL("CREATE TABLE IF NOT EXISTS `profiles` (`id` TEXT NOT NULL, `displayName` TEXT NOT NULL, `defaultMode` TEXT NOT NULL, `localCurrency` TEXT NOT NULL, `createdAt` INTEGER NOT NULL, `updatedAt` INTEGER NOT NULL, PRIMARY KEY(`id`))")
                db.execSQL("CREATE TABLE IF NOT EXISTS `style_preferences` (`profileId` TEXT NOT NULL, `favoriteColors` TEXT NOT NULL, `avoidedColors` TEXT NOT NULL, `workplaceRules` TEXT NOT NULL, `updatedAt` INTEGER NOT NULL, PRIMARY KEY(`profileId`))")
                db.execSQL("CREATE TABLE IF NOT EXISTS `garments` (`id` TEXT NOT NULL, `name` TEXT NOT NULL, `category` TEXT NOT NULL, `primaryColor` TEXT NOT NULL, `availability` TEXT NOT NULL, `brand` TEXT, `sizeLabel` TEXT, `imagePath` TEXT, `createdAt` INTEGER NOT NULL, `updatedAt` INTEGER NOT NULL, `deletedAt` INTEGER, PRIMARY KEY(`id`))")
                db.execSQL("CREATE TABLE IF NOT EXISTS `garment_images` (`id` TEXT NOT NULL, `garmentId` TEXT NOT NULL, `localPath` TEXT NOT NULL, `sortOrder` INTEGER NOT NULL, `createdAt` INTEGER NOT NULL, PRIMARY KEY(`id`))")
                db.execSQL("CREATE INDEX IF NOT EXISTS `index_garment_images_garmentId` ON `garment_images` (`garmentId`)")
                db.execSQL("CREATE TABLE IF NOT EXISTS `care_tasks` (`id` TEXT NOT NULL, `garmentId` TEXT NOT NULL, `taskType` TEXT NOT NULL, `status` TEXT NOT NULL, `dueAt` INTEGER, `notes` TEXT NOT NULL, `createdAt` INTEGER NOT NULL, `updatedAt` INTEGER NOT NULL, PRIMARY KEY(`id`))")
                db.execSQL("CREATE INDEX IF NOT EXISTS `index_care_tasks_garmentId` ON `care_tasks` (`garmentId`)")
                db.execSQL("CREATE TABLE IF NOT EXISTS `outfits` (`id` TEXT NOT NULL, `name` TEXT NOT NULL, `source` TEXT NOT NULL, `createdAt` INTEGER NOT NULL, `updatedAt` INTEGER NOT NULL, `deletedAt` INTEGER, PRIMARY KEY(`id`))")
                db.execSQL("CREATE TABLE IF NOT EXISTS `outfit_pieces` (`outfitId` TEXT NOT NULL, `slot` TEXT NOT NULL, `garmentId` TEXT, `catalogueGarmentId` TEXT, `createdAt` INTEGER NOT NULL, PRIMARY KEY(`outfitId`, `slot`))")
            }
        }
        private val MIGRATION_2_3 = object : Migration(2, 3) {
            override fun migrate(db: SupportSQLiteDatabase) {
                val tables = listOf(
                    "CREATE TABLE IF NOT EXISTS `measurements` (`id` TEXT NOT NULL, `profileId` TEXT NOT NULL, `label` TEXT NOT NULL, `chestCm` REAL, `waistCm` REAL, `inseamCm` REAL, `updatedAt` INTEGER NOT NULL, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `dress_code_rules` (`id` TEXT NOT NULL, `profileId` TEXT NOT NULL, `name` TEXT NOT NULL, `daysCsv` TEXT NOT NULL, `mode` TEXT NOT NULL, `ruleJson` TEXT NOT NULL, `enabled` INTEGER NOT NULL, `updatedAt` INTEGER NOT NULL, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `garment_colors` (`id` TEXT NOT NULL, `garmentId` TEXT NOT NULL, `canonicalName` TEXT NOT NULL, `rgbHex` TEXT NOT NULL, `proportion` REAL NOT NULL, `createdAt` INTEGER NOT NULL, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `garment_availability` (`id` TEXT NOT NULL, `garmentId` TEXT NOT NULL, `state` TEXT NOT NULL, `effectiveFrom` INTEGER NOT NULL, `effectiveUntil` INTEGER, `note` TEXT NOT NULL, `updatedAt` INTEGER NOT NULL, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `tailoring_tasks` (`id` TEXT NOT NULL, `garmentId` TEXT NOT NULL, `taskType` TEXT NOT NULL, `status` TEXT NOT NULL, `appointmentAt` INTEGER, `notes` TEXT NOT NULL, `updatedAt` INTEGER NOT NULL, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `outfit_validations` (`id` TEXT NOT NULL, `outfitId` TEXT NOT NULL, `ruleSetVersion` TEXT NOT NULL, `approved` INTEGER NOT NULL, `score` INTEGER, `reasonsJson` TEXT NOT NULL, `createdAt` INTEGER NOT NULL, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `styling_rule_sets` (`id` TEXT NOT NULL, `version` TEXT NOT NULL, `name` TEXT NOT NULL, `rulesJson` TEXT NOT NULL, `active` INTEGER NOT NULL, `createdAt` INTEGER NOT NULL, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `collections` (`id` TEXT NOT NULL, `name` TEXT NOT NULL, `description` TEXT NOT NULL, `source` TEXT NOT NULL, `manifestVersion` TEXT NOT NULL, `createdAt` INTEGER NOT NULL, `updatedAt` INTEGER NOT NULL, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `collection_assets` (`id` TEXT NOT NULL, `collectionId` TEXT NOT NULL, `assetPath` TEXT NOT NULL, `contentType` TEXT NOT NULL, `license` TEXT NOT NULL, `provenance` TEXT NOT NULL, `checksum` TEXT NOT NULL, `createdAt` INTEGER NOT NULL, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `occasions` (`id` TEXT NOT NULL, `name` TEXT NOT NULL, `dressCode` TEXT NOT NULL, `notes` TEXT NOT NULL, `active` INTEGER NOT NULL, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `calendar_events` (`id` TEXT NOT NULL, `title` TEXT NOT NULL, `occasionId` TEXT, `startsAt` INTEGER NOT NULL, `endsAt` INTEGER, `dressCodeOverride` TEXT, `source` TEXT NOT NULL, `updatedAt` INTEGER NOT NULL, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `reminder_settings` (`profileId` TEXT NOT NULL, `eveningEnabled` INTEGER NOT NULL, `eveningMinuteOfDay` INTEGER NOT NULL, `morningEnabled` INTEGER NOT NULL, `morningMinuteOfDay` INTEGER NOT NULL, `updatedAt` INTEGER NOT NULL, PRIMARY KEY(`profileId`))",
                    "CREATE TABLE IF NOT EXISTS `checklist_items` (`id` TEXT NOT NULL, `scheduledDateIso` TEXT NOT NULL, `label` TEXT NOT NULL, `garmentId` TEXT, `checked` INTEGER NOT NULL, `updatedAt` INTEGER NOT NULL, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `wear_events` (`id` TEXT NOT NULL, `outfitId` TEXT NOT NULL, `wornAt` INTEGER NOT NULL, `scheduledDateIso` TEXT, `notes` TEXT NOT NULL, `createdAt` INTEGER NOT NULL, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `outfit_feedback` (`id` TEXT NOT NULL, `wearEventId` TEXT NOT NULL, `comfort` INTEGER, `fit` INTEGER, `confidence` INTEGER, `satisfaction` INTEGER, `comment` TEXT NOT NULL, `createdAt` INTEGER NOT NULL, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `shopping_wishes` (`id` TEXT NOT NULL, `name` TEXT NOT NULL, `category` TEXT NOT NULL, `targetPriceMinor` INTEGER, `currency` TEXT NOT NULL, `sourceUrl` TEXT, `status` TEXT NOT NULL, `createdAt` INTEGER NOT NULL, `updatedAt` INTEGER NOT NULL, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `budgets` (`id` TEXT NOT NULL, `name` TEXT NOT NULL, `limitMinor` INTEGER NOT NULL, `currency` TEXT NOT NULL, `periodStart` INTEGER, `periodEnd` INTEGER, `updatedAt` INTEGER NOT NULL, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `packing_trips` (`id` TEXT NOT NULL, `name` TEXT NOT NULL, `destination` TEXT NOT NULL, `startsAt` INTEGER NOT NULL, `endsAt` INTEGER NOT NULL, `notes` TEXT NOT NULL, `createdAt` INTEGER NOT NULL, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `packing_items` (`id` TEXT NOT NULL, `tripId` TEXT NOT NULL, `garmentId` TEXT, `label` TEXT NOT NULL, `packed` INTEGER NOT NULL, `updatedAt` INTEGER NOT NULL, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `user_favorites` (`id` TEXT NOT NULL, `targetType` TEXT NOT NULL, `targetId` TEXT NOT NULL, `createdAt` INTEGER NOT NULL, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `sync_journal` (`id` TEXT NOT NULL, `entityType` TEXT NOT NULL, `entityId` TEXT NOT NULL, `operation` TEXT NOT NULL, `entityVersion` INTEGER NOT NULL, `payloadHash` TEXT NOT NULL, `state` TEXT NOT NULL, `createdAt` INTEGER NOT NULL, `lastError` TEXT, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `backup_metadata` (`id` TEXT NOT NULL, `schemaVersion` INTEGER NOT NULL, `archiveName` TEXT NOT NULL, `checksum` TEXT NOT NULL, `encrypted` INTEGER NOT NULL, `createdAt` INTEGER NOT NULL, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `weather_snapshots` (`id` TEXT NOT NULL, `locationLabel` TEXT NOT NULL, `observedAt` INTEGER NOT NULL, `temperatureC` REAL, `condition` TEXT NOT NULL, `source` TEXT NOT NULL, `expiresAt` INTEGER, PRIMARY KEY(`id`))",
                    "CREATE TABLE IF NOT EXISTS `content_manifests` (`id` TEXT NOT NULL, `version` TEXT NOT NULL, `collectionId` TEXT, `checksum` TEXT NOT NULL, `source` TEXT NOT NULL, `appliedAt` INTEGER NOT NULL, PRIMARY KEY(`id`))"
                )
                tables.forEach(db::execSQL)
                listOf("dress_code_rules:profileId", "garment_colors:garmentId", "garment_availability:garmentId", "tailoring_tasks:garmentId", "outfit_validations:outfitId", "collection_assets:collectionId", "calendar_events:occasionId", "checklist_items:scheduledDateIso", "wear_events:outfitId", "outfit_feedback:wearEventId", "packing_items:tripId", "packing_items:garmentId", "user_favorites:targetId", "sync_journal:entityId").forEach { spec ->
                    val (table, column) = spec.split(":"); db.execSQL("CREATE INDEX IF NOT EXISTS `index_${table}_${column}` ON `$table` (`$column`)")
                }
            }
        }
        private val MIGRATION_3_4 = object : Migration(3, 4) {
            override fun migrate(db: SupportSQLiteDatabase) {
                db.execSQL("ALTER TABLE `catalogue_outfits` ADD COLUMN `primaryColor` TEXT NOT NULL DEFAULT 'Navy'")
                db.execSQL("ALTER TABLE `catalogue_outfits` ADD COLUMN `secondaryColor` TEXT NOT NULL DEFAULT 'White'")
                db.execSQL("ALTER TABLE `catalogue_outfits` ADD COLUMN `fabric` TEXT NOT NULL DEFAULT 'Wool'")
                db.execSQL("ALTER TABLE `catalogue_outfits` ADD COLUMN `pattern` TEXT NOT NULL DEFAULT 'Plain'")
                db.execSQL("ALTER TABLE `catalogue_outfits` ADD COLUMN `accessories` TEXT NOT NULL DEFAULT ''")
                db.execSQL("ALTER TABLE `catalogue_outfits` ADD COLUMN `weather` TEXT NOT NULL DEFAULT 'Mild'")
                db.execSQL("ALTER TABLE `catalogue_outfits` ADD COLUMN `collectionId` TEXT NOT NULL DEFAULT 'professional'")
                db.execSQL("ALTER TABLE `catalogue_outfits` ADD COLUMN `previewKind` TEXT NOT NULL DEFAULT 'ORIGINAL_PROGRAMMATIC_FLATLAY'")
            }
        }
        private val MIGRATION_4_5 = object : Migration(4, 5) {
            override fun migrate(db: SupportSQLiteDatabase) {
                db.execSQL("ALTER TABLE garments ADD COLUMN fabric TEXT NOT NULL DEFAULT ''")
                db.execSQL("ALTER TABLE garments ADD COLUMN pattern TEXT NOT NULL DEFAULT ''")
                db.execSQL("ALTER TABLE garments ADD COLUMN fit TEXT NOT NULL DEFAULT ''")
                db.execSQL("ALTER TABLE garments ADD COLUMN condition TEXT NOT NULL DEFAULT 'GOOD'")
                db.execSQL("ALTER TABLE garments ADD COLUMN tailoringNotes TEXT NOT NULL DEFAULT ''")
                db.execSQL("ALTER TABLE garments ADD COLUMN purchaseCostMinor INTEGER")
                db.execSQL("ALTER TABLE garments ADD COLUMN purchaseDate INTEGER")
            }
        }
        private val MIGRATION_5_6 = object : Migration(5, 6) {
            override fun migrate(db: SupportSQLiteDatabase) {
                db.execSQL("ALTER TABLE scheduled_outfits ADD COLUMN updatedAt INTEGER NOT NULL DEFAULT 0")
                db.execSQL("ALTER TABLE reminder_settings ADD COLUMN weekdaysCsv TEXT NOT NULL DEFAULT '1,2,3,4,5,6,7'")
            }
        }
        private val MIGRATION_6_7 = object : Migration(6, 7) {
            override fun migrate(db: SupportSQLiteDatabase) {
                db.execSQL("CREATE TABLE IF NOT EXISTS `garment_wear_events` (`id` TEXT NOT NULL, `garmentId` TEXT NOT NULL, `wornAt` INTEGER NOT NULL, `scheduledDateIso` TEXT, `notes` TEXT NOT NULL, `createdAt` INTEGER NOT NULL, PRIMARY KEY(`id`))")
                db.execSQL("CREATE INDEX IF NOT EXISTS `index_garment_wear_events_garmentId` ON `garment_wear_events` (`garmentId`)")
                db.execSQL("CREATE UNIQUE INDEX IF NOT EXISTS `index_garment_wear_events_garmentId_scheduledDateIso` ON `garment_wear_events` (`garmentId`, `scheduledDateIso`)")
            }
        }
        private val MIGRATION_7_8 = object : Migration(7, 8) {
            override fun migrate(db: SupportSQLiteDatabase) {
                db.execSQL("ALTER TABLE style_preferences ADD COLUMN preferredFits TEXT NOT NULL DEFAULT ''")
            }
        }
        @Volatile private var instance: MenStyleDatabase? = null
        fun closeAndReset() = synchronized(this) { instance?.close(); instance = null }
        fun get(context: Context): MenStyleDatabase = instance ?: synchronized(this) {
            instance ?: Room.databaseBuilder(context.applicationContext, MenStyleDatabase::class.java, "menstyle.db")
                .addMigrations(MIGRATION_1_2, MIGRATION_2_3, MIGRATION_3_4, MIGRATION_4_5, MIGRATION_5_6, MIGRATION_6_7, MIGRATION_7_8)
                .build().also { instance = it }
        }
    }
}
