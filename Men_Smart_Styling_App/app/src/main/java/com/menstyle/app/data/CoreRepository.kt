package com.menstyle.app.data

import androidx.room.withTransaction
import kotlinx.coroutines.flow.Flow
import java.util.UUID

/** Repository boundary for local-first planning, care, preference and sync records. */
class CoreRepository(private val database: MenStyleDatabase) {
    private val dao = database.core()
    val calendarEvents: Flow<List<CalendarEventEntity>> = dao.events()
    val wearHistory: Flow<List<WearEventEntity>> = dao.wearHistory()
    val feedbackHistory: Flow<List<OutfitFeedbackEntity>> = dao.feedbackHistory()
    val pendingSync: Flow<List<SyncJournalEntity>> = dao.pendingSync()

    suspend fun saveEventAndQueue(event: CalendarEventEntity) {
        database.withTransaction {
        dao.calendarEvent(event)
        dao.journal(SyncJournalEntity(UUID.randomUUID().toString(), "CalendarEvent", event.id, "UPSERT", 1, event.updatedAt.toString()))
        }
    }

    suspend fun recordWearAndFeedback(wear: WearEventEntity, feedback: OutfitFeedbackEntity?) {
        database.withTransaction {
        dao.wear(wear)
        feedback?.let { dao.feedback(it) }
        }
    }
    suspend fun recordFeedback(wearEventId: String, comfort: Int, fit: Int, confidence: Int, satisfaction: Int, comment: String) {
        listOf(comfort, fit, confidence, satisfaction).forEach { require(it in 1..5) { "Ratings must be 1 to 5." } }
        dao.feedback(OutfitFeedbackEntity(UUID.randomUUID().toString(), wearEventId, comfort, fit, confidence, satisfaction, comment.trim()))
    }

    suspend fun recordOutfitFeedback(outfitId: String, comfort: Int, fit: Int, confidence: Int, satisfaction: Int, comment: String) {
        require(outfitId.isNotBlank()) { "Choose an outfit to rate." }
        val wear = WearEventEntity(UUID.randomUUID().toString(), outfitId, System.currentTimeMillis(), null, "User-confirmed post-wear feedback")
        recordWearAndFeedback(wear, OutfitFeedbackEntity(UUID.randomUUID().toString(), wear.id, comfort, fit, confidence, satisfaction, comment.trim()))
    }
}
