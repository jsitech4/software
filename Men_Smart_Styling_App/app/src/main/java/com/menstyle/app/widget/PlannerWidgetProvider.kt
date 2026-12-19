package com.menstyle.app.widget

import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.widget.RemoteViews
import com.menstyle.app.MainActivity
import com.menstyle.app.R
import com.menstyle.app.data.MenStyleDatabase
import com.menstyle.app.data.PlannerRepository
import kotlinx.coroutines.runBlocking
import java.time.LocalDate

/** Home-screen view of the persisted plan. It never derives an outfit from transient UI state. */
class PlannerWidgetProvider : AppWidgetProvider() {
    override fun onUpdate(context: Context, manager: AppWidgetManager, ids: IntArray) {
        ids.forEach { update(context, manager, it) }
    }

    companion object {
        fun updateAll(context: Context) {
            val manager = AppWidgetManager.getInstance(context)
            val component = ComponentName(context, PlannerWidgetProvider::class.java)
            manager.getAppWidgetIds(component).forEach { update(context, manager, it) }
        }

        private fun update(context: Context, manager: AppWidgetManager, id: Int) = runBlocking {
            val views = RemoteViews(context.packageName, R.layout.widget_planned_outfit)
            val look = PlannerRepository(MenStyleDatabase.get(context)).scheduledLook(LocalDate.now().toString())
            views.setTextViewText(R.id.widget_title, if (look == null) "No outfit planned today" else look.name)
            views.setTextViewText(R.id.widget_detail, if (look == null) "Open MenStyle to plan your day" else "${look.shirt} · ${look.shoes}")
            if (look != null) {
                val asset = context.resources.getIdentifier("${look.id.replace('-', '_')}_realistic", "drawable", context.packageName)
                if (asset != 0) views.setImageViewResource(R.id.widget_image, asset)
            }
            val pending = PendingIntent.getActivity(context, 0, Intent(context, MainActivity::class.java), PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
            views.setOnClickPendingIntent(R.id.widget_root, pending)
            manager.updateAppWidget(id, views)
        }
    }
}
