package com.menstyle.app

import android.appwidget.AppWidgetManager
import android.content.ComponentName
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.menstyle.app.widget.PlannerWidgetProvider
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class PlannerWidgetInstrumentedTest {
    @Test fun providerIsRegisteredAndAcceptsAnOfflineUpdate() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext.applicationContext
        val component = ComponentName(context, PlannerWidgetProvider::class.java)
        val receiver = context.packageManager.getReceiverInfo(component, 0)

        assertTrue(receiver.enabled)
        PlannerWidgetProvider().onUpdate(context, AppWidgetManager.getInstance(context), intArrayOf())
    }
}
