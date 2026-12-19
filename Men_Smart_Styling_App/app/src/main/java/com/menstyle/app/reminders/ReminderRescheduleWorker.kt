package com.menstyle.app.reminders

import android.content.Context
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import com.menstyle.app.data.MenStyleDatabase
import com.menstyle.app.data.PlannerRepository
import kotlinx.coroutines.flow.first

/** Rebuilds inexact reminder work after boot, timezone or clock changes from persisted Room schedules. */
class ReminderRescheduleWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        val repository = PlannerRepository(MenStyleDatabase.get(applicationContext))
        val settings = repository.settings.first() ?: return Result.success()
        ReminderScheduler.reschedule(applicationContext, repository.schedules.first(), settings)
        return Result.success()
    }
}
