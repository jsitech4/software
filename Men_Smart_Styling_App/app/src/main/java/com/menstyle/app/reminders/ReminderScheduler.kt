package com.menstyle.app.reminders

import android.content.Context
import androidx.work.ExistingWorkPolicy
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager
import com.menstyle.app.data.ReminderSettingsEntity
import com.menstyle.app.data.ScheduledOutfitEntity
import java.time.Duration
import java.time.LocalDate
import java.time.LocalDateTime
import java.util.concurrent.TimeUnit

object ReminderScheduler {
    const val EVENING = "EVENING"
    const val MORNING = "MORNING"

    fun scheduleTomorrowPreparation(context: Context) {
        scheduleForDate(context, LocalDate.now().plusDays(1), com.menstyle.app.data.ReminderSettingsEntity(profileId = "local-profile", eveningEnabled = true))
    }

    fun reschedule(context: Context, schedules: List<ScheduledOutfitEntity>, settings: ReminderSettingsEntity) {
        schedules.forEach { scheduleForDate(context, LocalDate.parse(it.dateIso), settings) }
    }

    fun scheduleForDate(context: Context, date: LocalDate, settings: ReminderSettingsEntity) {
        val allowed = settings.weekdaysCsv.split(',').mapNotNull { it.toIntOrNull() }.toSet()
        if (date.dayOfWeek.value !in allowed) {
            cancelForDate(context, date)
            return
        }
        if (settings.eveningEnabled) enqueue(context, date, EVENING, settings.eveningMinuteOfDay, previousDay = true)
        else cancel(context, date, EVENING)
        if (settings.morningEnabled) enqueue(context, date, MORNING, settings.morningMinuteOfDay, previousDay = false)
        else cancel(context, date, MORNING)
    }

    fun cancelForDate(context: Context, date: LocalDate) {
        cancel(context, date, EVENING); cancel(context, date, MORNING)
    }

    private fun enqueue(context: Context, date: LocalDate, kind: String, minute: Int, previousDay: Boolean) {
        val now = LocalDateTime.now()
        val target = ReminderTiming.nextRun(date, minute, previousDay)
        if (!target.isAfter(now)) { cancel(context, date, kind); return }
        val request = OneTimeWorkRequestBuilder<PreparationReminderWorker>()
            .setInitialDelay(Duration.between(now, target).toMinutes().coerceAtLeast(1), TimeUnit.MINUTES)
            .setInputData(androidx.work.workDataOf("dateIso" to date.toString(), "kind" to kind))
            .addTag("outfit-reminder")
            .build()
        WorkManager.getInstance(context).enqueueUniqueWork(workName(date, kind), ExistingWorkPolicy.REPLACE, request)
    }

    private fun cancel(context: Context, date: LocalDate, kind: String) = WorkManager.getInstance(context).cancelUniqueWork(workName(date, kind))
    private fun workName(date: LocalDate, kind: String) = "outfit-reminder:${date}:$kind"
}
