package com.menstyle.app.data

import androidx.room.withTransaction
import kotlinx.coroutines.flow.Flow
import java.time.LocalDate
import java.util.UUID

class CareAnalyticsRepository(private val database: MenStyleDatabase) {
    private val wardrobe = database.wardrobe()
    private val core = database.core()
    val careTasks: Flow<List<CareTaskEntity>> = wardrobe.careTasks()
    val tailoringTasks: Flow<List<TailoringTaskEntity>> = core.tailoringTasks()
    val garmentWear: Flow<List<GarmentWearEventEntity>> = core.garmentWearHistory()
    val wishes: Flow<List<ShoppingWishEntity>> = core.shopping()
    val budgets: Flow<List<BudgetEntity>> = core.budgets()

    suspend fun addCare(garmentId: String, taskType: String, dueAt: Long?, notes: String) {
        require(taskType in setOf("LAUNDRY", "IRONING", "DRY_CLEANING", "REPAIR")) { "Choose laundry, ironing, dry cleaning, or repair." }
        val garment = requireNotNull(wardrobe.garmentById(garmentId)) { "Garment no longer exists." }
        val now = System.currentTimeMillis()
        database.withTransaction {
            wardrobe.upsertCareTask(CareTaskEntity(UUID.randomUUID().toString(), garmentId, taskType, "OPEN", dueAt, notes.trim(), now, now))
            wardrobe.upsertGarment(garment.copy(availability = availabilityFor(taskType), updatedAt = now))
            core.availability(GarmentAvailabilityEntity("$garmentId:current", garmentId, availabilityFor(taskType), now, null, "Care queue: $taskType", now))
        }
    }

    suspend fun completeCare(taskId: String) {
        val task = requireNotNull(wardrobe.careTaskById(taskId)) { "Care task no longer exists." }
        val garment = requireNotNull(wardrobe.garmentById(task.garmentId)) { "Garment no longer exists." }
        val now = System.currentTimeMillis()
        database.withTransaction {
            wardrobe.upsertCareTask(task.copy(status = "DONE", updatedAt = now))
            val remaining = wardrobe.openCareTasks(task.garmentId).filter { it.id != task.id }
            val next = remaining.firstOrNull()?.let { availabilityFor(it.taskType) } ?: "CLEAN"
            wardrobe.upsertGarment(garment.copy(availability = next, updatedAt = now))
            core.availability(GarmentAvailabilityEntity("${task.garmentId}:current", task.garmentId, next, now, null, "Care status updated", now))
        }
    }

    suspend fun addTailoring(garmentId: String, taskType: String, appointmentAt: Long?, notes: String) {
        require(taskType.trim().isNotEmpty()) { "Describe the alteration." }
        requireNotNull(wardrobe.garmentById(garmentId)) { "Garment no longer exists." }
        core.tailoring(TailoringTaskEntity(UUID.randomUUID().toString(), garmentId, taskType.trim(), "OPEN", appointmentAt, notes.trim()))
    }

    suspend fun recordWear(garmentId: String, scheduledDateIso: String?, notes: String) {
        val garment = requireNotNull(wardrobe.garmentById(garmentId)) { "Garment no longer exists." }
        require(garment.availability == "CLEAN" && garment.condition != "NEEDS_REPAIR") { "Only clean, wearable garments can be recorded as worn." }
        scheduledDateIso?.let { LocalDate.parse(it) }
        core.garmentWear(GarmentWearEventEntity(UUID.randomUUID().toString(), garmentId, System.currentTimeMillis(), scheduledDateIso, notes.trim()))
    }

    suspend fun saveWish(name: String, category: String, targetPriceMinor: Long?, currency: String = "NGN") {
        require(name.trim().length >= 2) { "Give the shopping item a name." }
        require(category.trim().isNotEmpty()) { "Choose a category." }
        require(targetPriceMinor == null || targetPriceMinor >= 0) { "Price cannot be negative." }
        core.shopping(ShoppingWishEntity(UUID.randomUUID().toString(), name.trim(), category.trim(), targetPriceMinor, currency, null, "OPEN"))
    }
    suspend fun markWishPurchased(wish: ShoppingWishEntity) = core.shopping(wish.copy(status = "PURCHASED", updatedAt = System.currentTimeMillis()))
    suspend fun saveBudget(name: String, limitMinor: Long, currency: String = "NGN") {
        require(name.trim().length >= 2 && limitMinor > 0) { "Enter a budget name and a positive amount." }
        core.budget(BudgetEntity(UUID.randomUUID().toString(), name.trim(), limitMinor, currency, null, null))
    }
    private fun availabilityFor(taskType: String) = when (taskType) { "LAUNDRY" -> "LAUNDRY"; "IRONING" -> "IRONING"; "DRY_CLEANING" -> "DRY_CLEANING"; else -> "REPAIR" }
}
