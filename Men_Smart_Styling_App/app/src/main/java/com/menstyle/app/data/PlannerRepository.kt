package com.menstyle.app.data

import androidx.room.withTransaction
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.first
import java.util.UUID

/** Transactional local planner source of truth. A schedule is never created without its checklist. */
class PlannerRepository(private val database: MenStyleDatabase) {
    private val outfits = database.outfits()
    private val core = database.core()
    val schedules: Flow<List<ScheduledOutfitEntity>> = outfits.schedule()
    val settings: Flow<ReminderSettingsEntity?> = core.reminderSettings()
    val checklists: Flow<List<ChecklistItemEntity>> = core.checklists()

    suspend fun assign(dateIso: String, savedOutfitId: String) {
        require(dateIso.matches(Regex("\\d{4}-\\d{2}-\\d{2}"))) { "Use a valid YYYY-MM-DD date." }
        val saved = requireNotNull(outfits.savedById(savedOutfitId)) { "The selected saved outfit no longer exists." }
        val look = requireNotNull(outfits.catalogueById(saved.catalogueId)) { "The source catalogue outfit is unavailable." }
        require(look.previewKind == "ORIGINAL_GENERATED_PHOTOREALISTIC_FLATLAY") {
            "This look needs its exact offline photo before it can be added to the visual planner."
        }
        val now = System.currentTimeMillis()
        database.withTransaction {
            outfits.schedule(ScheduledOutfitEntity(dateIso, savedOutfitId, updatedAt = now))
            core.removeChecklistForDate(dateIso)
            checklistLabels(look).forEachIndexed { index, label ->
                core.checklist(ChecklistItemEntity("$dateIso:$index", dateIso, label, garmentId = null, checked = false, updatedAt = now))
            }
        }
    }

    suspend fun remove(dateIso: String) = database.withTransaction {
        outfits.removeSchedule(dateIso)
        core.removeChecklistForDate(dateIso)
    }

    suspend fun setChecklistChecked(id: String, dateIso: String, checked: Boolean) {
        val item = core.checklistForDate(dateIso).firstOrNull { it.id == id } ?: return
        core.checklist(item.copy(checked = checked, updatedAt = System.currentTimeMillis()))
    }

    suspend fun saveReminderSettings(settings: ReminderSettingsEntity) {
        require(settings.eveningMinuteOfDay in 0..1439 && settings.morningMinuteOfDay in 0..1439) { "Reminder times must be valid minutes of day." }
        val days = settings.weekdaysCsv.split(',').mapNotNull { it.toIntOrNull() }
        require(days.all { it in 1..7 }) { "Reminder weekdays are invalid." }
        core.reminder(settings.copy(updatedAt = System.currentTimeMillis()))
    }

    suspend fun scheduledLook(dateIso: String): CatalogueOutfitEntity? {
        val scheduled = schedulesSnapshot().firstOrNull { it.dateIso == dateIso } ?: return null
        val catalogueId = outfits.savedById(scheduled.savedOutfitId)?.catalogueId ?: return null
        return outfits.catalogueById(catalogueId)
    }

    private suspend fun schedulesSnapshot(): List<ScheduledOutfitEntity> = schedules.first()

    private fun checklistLabels(look: CatalogueOutfitEntity): List<String> = buildList {
        add("Shirt: ${look.shirt}")
        add("Trousers: ${look.trousers}")
        add("Shoes: ${look.shoes}")
        add("Belt: ${look.belt}")
        look.tie?.let { add("Tie: $it") }
        look.accessories.split(';').map(String::trim).filter(String::isNotBlank).forEach { add("Accessory: $it") }
    }
}
