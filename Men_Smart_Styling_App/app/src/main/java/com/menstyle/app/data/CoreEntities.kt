package com.menstyle.app.data

import androidx.room.Entity
import androidx.room.Index
import androidx.room.PrimaryKey
import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import kotlinx.coroutines.flow.Flow

@Entity(tableName = "measurements") data class MeasurementsEntity(@PrimaryKey val id:String, val profileId:String, val label:String, val chestCm:Double?, val waistCm:Double?, val inseamCm:Double?, val updatedAt:Long=System.currentTimeMillis())
@Entity(tableName = "dress_code_rules", indices=[Index("profileId")]) data class DressCodeRuleEntity(@PrimaryKey val id:String, val profileId:String, val name:String, val daysCsv:String, val mode:String, val ruleJson:String, val enabled:Boolean=true, val updatedAt:Long=System.currentTimeMillis())
@Entity(tableName = "garment_colors", indices=[Index("garmentId")]) data class GarmentColorEntity(@PrimaryKey val id:String, val garmentId:String, val canonicalName:String, val rgbHex:String, val proportion:Double, val createdAt:Long=System.currentTimeMillis())
@Entity(tableName = "garment_availability", indices=[Index("garmentId")]) data class GarmentAvailabilityEntity(@PrimaryKey val id:String, val garmentId:String, val state:String, val effectiveFrom:Long, val effectiveUntil:Long?, val note:String="", val updatedAt:Long=System.currentTimeMillis())
@Entity(tableName = "tailoring_tasks", indices=[Index("garmentId")]) data class TailoringTaskEntity(@PrimaryKey val id:String, val garmentId:String, val taskType:String, val status:String="OPEN", val appointmentAt:Long?, val notes:String="", val updatedAt:Long=System.currentTimeMillis())
@Entity(tableName = "outfit_validations", indices=[Index("outfitId")]) data class OutfitValidationEntity(@PrimaryKey val id:String, val outfitId:String, val ruleSetVersion:String, val approved:Boolean, val score:Int?, val reasonsJson:String, val createdAt:Long=System.currentTimeMillis())
@Entity(tableName = "styling_rule_sets") data class StylingRuleSetEntity(@PrimaryKey val id:String, val version:String, val name:String, val rulesJson:String, val active:Boolean, val createdAt:Long=System.currentTimeMillis())
@Entity(tableName = "collections") data class CollectionEntity(@PrimaryKey val id:String, val name:String, val description:String="", val source:String, val manifestVersion:String, val createdAt:Long=System.currentTimeMillis(), val updatedAt:Long=System.currentTimeMillis())
@Entity(tableName = "collection_assets", indices=[Index("collectionId")]) data class CollectionAssetEntity(@PrimaryKey val id:String, val collectionId:String, val assetPath:String, val contentType:String, val license:String, val provenance:String, val checksum:String, val createdAt:Long=System.currentTimeMillis())
@Entity(tableName = "occasions") data class OccasionEntity(@PrimaryKey val id:String, val name:String, val dressCode:String, val notes:String="", val active:Boolean=true)
@Entity(tableName = "calendar_events", indices=[Index("occasionId")]) data class CalendarEventEntity(@PrimaryKey val id:String, val title:String, val occasionId:String?, val startsAt:Long, val endsAt:Long?, val dressCodeOverride:String?, val source:String="LOCAL", val updatedAt:Long=System.currentTimeMillis())
@Entity(tableName = "reminder_settings") data class ReminderSettingsEntity(@PrimaryKey val profileId:String, val eveningEnabled:Boolean=false, val eveningMinuteOfDay:Int=1140, val morningEnabled:Boolean=false, val morningMinuteOfDay:Int=420, val weekdaysCsv:String="1,2,3,4,5,6,7", val updatedAt:Long=System.currentTimeMillis())
@Entity(tableName = "checklist_items", indices=[Index("scheduledDateIso")]) data class ChecklistItemEntity(@PrimaryKey val id:String, val scheduledDateIso:String, val label:String, val garmentId:String?, val checked:Boolean=false, val updatedAt:Long=System.currentTimeMillis())
@Entity(tableName = "wear_events", indices=[Index("outfitId")]) data class WearEventEntity(@PrimaryKey val id:String, val outfitId:String, val wornAt:Long, val scheduledDateIso:String?, val notes:String="", val createdAt:Long=System.currentTimeMillis())
@Entity(tableName = "garment_wear_events", indices=[Index("garmentId"), Index(value=["garmentId", "scheduledDateIso"], unique=true)]) data class GarmentWearEventEntity(@PrimaryKey val id:String, val garmentId:String, val wornAt:Long, val scheduledDateIso:String?, val notes:String="", val createdAt:Long=System.currentTimeMillis())
@Entity(tableName = "outfit_feedback", indices=[Index("wearEventId")]) data class OutfitFeedbackEntity(@PrimaryKey val id:String, val wearEventId:String, val comfort:Int?, val fit:Int?, val confidence:Int?, val satisfaction:Int?, val comment:String="", val createdAt:Long=System.currentTimeMillis())
@Entity(tableName = "shopping_wishes") data class ShoppingWishEntity(@PrimaryKey val id:String, val name:String, val category:String, val targetPriceMinor:Long?, val currency:String="NGN", val sourceUrl:String?, val status:String="OPEN", val createdAt:Long=System.currentTimeMillis(), val updatedAt:Long=System.currentTimeMillis())
@Entity(tableName = "budgets") data class BudgetEntity(@PrimaryKey val id:String, val name:String, val limitMinor:Long, val currency:String="NGN", val periodStart:Long?, val periodEnd:Long?, val updatedAt:Long=System.currentTimeMillis())
@Entity(tableName = "packing_trips") data class PackingTripEntity(@PrimaryKey val id:String, val name:String, val destination:String, val startsAt:Long, val endsAt:Long, val notes:String="", val createdAt:Long=System.currentTimeMillis())
@Entity(tableName = "packing_items", indices=[Index("tripId"),Index("garmentId")]) data class PackingItemEntity(@PrimaryKey val id:String, val tripId:String, val garmentId:String?, val label:String, val packed:Boolean=false, val updatedAt:Long=System.currentTimeMillis())
@Entity(tableName = "user_favorites", indices=[Index("targetId")]) data class UserFavoriteEntity(@PrimaryKey val id:String, val targetType:String, val targetId:String, val createdAt:Long=System.currentTimeMillis())
@Entity(tableName = "sync_journal", indices=[Index("entityId")]) data class SyncJournalEntity(@PrimaryKey val id:String, val entityType:String, val entityId:String, val operation:String, val entityVersion:Long, val payloadHash:String, val state:String="PENDING", val createdAt:Long=System.currentTimeMillis(), val lastError:String?=null)
@Entity(tableName = "backup_metadata") data class BackupMetadataEntity(@PrimaryKey val id:String, val schemaVersion:Int, val archiveName:String, val checksum:String, val encrypted:Boolean, val createdAt:Long=System.currentTimeMillis())
@Entity(tableName = "weather_snapshots") data class WeatherSnapshotEntity(@PrimaryKey val id:String, val locationLabel:String, val observedAt:Long, val temperatureC:Double?, val condition:String, val source:String="MANUAL", val expiresAt:Long?)
@Entity(tableName = "content_manifests") data class ContentManifestEntity(@PrimaryKey val id:String, val version:String, val collectionId:String?, val checksum:String, val source:String, val appliedAt:Long=System.currentTimeMillis())

@Dao
interface CoreDao {
    @Query("SELECT * FROM dress_code_rules WHERE profileId=:profileId AND enabled=1") fun activeDressCodeRules(profileId:String): Flow<List<DressCodeRuleEntity>>
    @Query("SELECT * FROM collections ORDER BY updatedAt DESC") fun collections(): Flow<List<CollectionEntity>>
    @Query("SELECT * FROM calendar_events ORDER BY startsAt") fun events(): Flow<List<CalendarEventEntity>>
    @Query("SELECT * FROM wear_events ORDER BY wornAt DESC") fun wearHistory(): Flow<List<WearEventEntity>>
    @Query("SELECT * FROM outfit_feedback ORDER BY createdAt DESC") fun feedbackHistory(): Flow<List<OutfitFeedbackEntity>>
    @Query("SELECT * FROM garment_wear_events ORDER BY wornAt DESC") fun garmentWearHistory(): Flow<List<GarmentWearEventEntity>>
    @Query("SELECT * FROM shopping_wishes ORDER BY updatedAt DESC") fun shopping(): Flow<List<ShoppingWishEntity>>
    @Query("SELECT * FROM budgets ORDER BY updatedAt DESC") fun budgets(): Flow<List<BudgetEntity>>
    @Query("SELECT * FROM weather_snapshots ORDER BY observedAt DESC") fun weatherSnapshots(): Flow<List<WeatherSnapshotEntity>>
    @Query("SELECT * FROM packing_trips ORDER BY startsAt DESC") fun trips(): Flow<List<PackingTripEntity>>
    @Query("SELECT * FROM packing_items WHERE tripId = :tripId ORDER BY label") fun packingForTrip(tripId: String): Flow<List<PackingItemEntity>>
    @Query("SELECT * FROM tailoring_tasks ORDER BY appointmentAt, updatedAt DESC") fun tailoringTasks(): Flow<List<TailoringTaskEntity>>
    @Query("SELECT * FROM shopping_wishes WHERE status='OPEN' ORDER BY updatedAt DESC") fun openShopping(): Flow<List<ShoppingWishEntity>>
    @Query("SELECT * FROM sync_journal WHERE state='PENDING' ORDER BY createdAt") fun pendingSync(): Flow<List<SyncJournalEntity>>
    @Query("SELECT * FROM reminder_settings WHERE profileId = :profileId LIMIT 1") fun reminderSettings(profileId: String = "local-profile"): Flow<ReminderSettingsEntity?>
    @Query("SELECT * FROM checklist_items ORDER BY scheduledDateIso, label") fun checklists(): Flow<List<ChecklistItemEntity>>
    @Query("SELECT * FROM checklist_items WHERE scheduledDateIso = :dateIso ORDER BY label") suspend fun checklistForDate(dateIso: String): List<ChecklistItemEntity>
    @Query("SELECT * FROM user_favorites WHERE targetType = :targetType ORDER BY createdAt DESC") fun favorites(targetType: String): Flow<List<UserFavoriteEntity>>
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun measurement(value:MeasurementsEntity)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun dressCode(value:DressCodeRuleEntity)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun garmentColor(value:GarmentColorEntity)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun availability(value:GarmentAvailabilityEntity)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun tailoring(value:TailoringTaskEntity)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun validation(value:OutfitValidationEntity)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun ruleSet(value:StylingRuleSetEntity)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun collection(value:CollectionEntity)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun collectionAsset(value:CollectionAssetEntity)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun occasion(value:OccasionEntity)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun calendarEvent(value:CalendarEventEntity)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun reminder(value:ReminderSettingsEntity)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun checklist(value:ChecklistItemEntity)
    @Query("DELETE FROM checklist_items WHERE scheduledDateIso = :dateIso") suspend fun removeChecklistForDate(dateIso: String)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun wear(value:WearEventEntity)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun garmentWear(value:GarmentWearEventEntity)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun feedback(value:OutfitFeedbackEntity)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun shopping(value:ShoppingWishEntity)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun budget(value:BudgetEntity)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun trip(value:PackingTripEntity)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun packing(value:PackingItemEntity)
    @Query("UPDATE packing_items SET packed = :packed, updatedAt = :updatedAt WHERE id = :id") suspend fun setPacked(id: String, packed: Boolean, updatedAt: Long)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun favorite(value:UserFavoriteEntity)
    @Query("DELETE FROM user_favorites WHERE targetType = :targetType AND targetId = :targetId") suspend fun removeFavorite(targetType: String, targetId: String)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun journal(value:SyncJournalEntity)
    @Query("UPDATE sync_journal SET state = :state, lastError = :lastError WHERE id = :id") suspend fun updateJournalState(id: String, state: String, lastError: String? = null)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun backup(value:BackupMetadataEntity)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun weather(value:WeatherSnapshotEntity)
    @Insert(onConflict=OnConflictStrategy.REPLACE) suspend fun manifest(value:ContentManifestEntity)
}
