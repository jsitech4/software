package com.menstyle.app.reminders

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.content.ContextCompat
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import com.menstyle.app.data.MenStyleDatabase
import com.menstyle.app.data.PlannerRepository

class PreparationReminderWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        if (Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(applicationContext, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) return Result.success()
        val manager = applicationContext.getSystemService(NotificationManager::class.java)
        val date = inputData.getString("dateIso") ?: return Result.success()
        val kind = inputData.getString("kind") ?: ReminderScheduler.EVENING
        val look = PlannerRepository(MenStyleDatabase.get(applicationContext)).scheduledLook(date) ?: return Result.success()
        val channelId = if (kind == ReminderScheduler.MORNING) "outfit_morning" else "outfit_preparation"
        manager.createNotificationChannel(NotificationChannel(channelId, if (kind == ReminderScheduler.MORNING) "Morning outfit" else "Outfit preparation", NotificationManager.IMPORTANCE_DEFAULT))
        val title = if (kind == ReminderScheduler.MORNING) "Today's outfit: ${look.name}" else "Prepare tomorrow: ${look.name}"
        val message = if (kind == ReminderScheduler.MORNING) "${look.shirt} · ${look.trousers} · ${look.shoes}" else "Check ${look.shirt}, ${look.trousers}, ${look.shoes}, ${look.belt} and accessories."
        val notification = NotificationCompat.Builder(applicationContext, channelId)
            .setSmallIcon(android.R.drawable.ic_dialog_info)
            .setContentTitle(title)
            .setContentText(message)
            .setAutoCancel(true)
            .build()
        manager.notify((date + kind).hashCode(), notification)
        return Result.success()
    }
}
