package com.menstyle.app.data

import kotlinx.coroutines.flow.first

sealed interface SyncResult {
    data object Unavailable : SyncResult
    data class Queued(val journalId: String) : SyncResult
    data class Synced(val journalId: String) : SyncResult
    data class Conflict(val entityId: String, val reason: String) : SyncResult
    data class Failed(val reason: String) : SyncResult
}

/** Cloud adapters must be explicitly configured and consented to; this app ships only the safe offline adapter. */
interface OptionalSyncProvider { suspend fun submit(entry: SyncJournalEntity): SyncResult }
class UnconfiguredSyncProvider : OptionalSyncProvider { override suspend fun submit(entry: SyncJournalEntity): SyncResult = SyncResult.Unavailable }

enum class ConflictChoice { KEEP_LOCAL, KEEP_REMOTE, REVIEW }
data class SyncRun(val submitted: Int, val queued: Int, val conflicts: Int, val unavailable: Boolean, val failures: Int)

/** Durable queue dispatcher. It never chooses last-write-wins for a conflict. */
class SyncCoordinator(private val dao: CoreDao, private val provider: OptionalSyncProvider = UnconfiguredSyncProvider()) {
    suspend fun flush(): SyncRun {
        var submitted = 0; var queued = 0; var conflicts = 0; var failures = 0; var unavailable = false
        for (entry in dao.pendingSync().first()) {
            when (val result = provider.submit(entry)) {
                SyncResult.Unavailable -> { unavailable = true; break }
                is SyncResult.Queued -> { dao.updateJournalState(entry.id, "QUEUED"); queued++ }
                is SyncResult.Synced -> { dao.updateJournalState(entry.id, "SYNCED"); submitted++ }
                is SyncResult.Conflict -> { dao.updateJournalState(entry.id, "CONFLICT", result.reason); conflicts++ }
                is SyncResult.Failed -> { dao.updateJournalState(entry.id, "FAILED", result.reason); failures++ }
            }
        }
        return SyncRun(submitted, queued, conflicts, unavailable, failures)
    }

    suspend fun resolveConflict(entryId: String, choice: ConflictChoice) {
        require(choice != ConflictChoice.REVIEW) { "Choose which version to keep before resolving a conflict." }
        dao.updateJournalState(entryId, "PENDING", "User chose ${choice.name.lowercase().replace('_', ' ')}; provider must apply it explicitly.")
    }
}
