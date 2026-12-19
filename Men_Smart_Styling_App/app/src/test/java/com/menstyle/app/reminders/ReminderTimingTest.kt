package com.menstyle.app.reminders

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.time.DayOfWeek
import java.time.LocalDate
import java.time.LocalDateTime

class ReminderTimingTest {
    @Test fun eveningPreparationIsScheduledOnThePreviousDay() {
        val runAt = ReminderTiming.nextRun(LocalDate.of(2026, 11, 16), 19 * 60 + 30, previousDay = true)

        assertEquals(LocalDateTime.of(2026, 11, 15, 19, 30), runAt)
    }

    @Test fun morningReminderAndWeekdaySelectionUseThePlannedDate() {
        val monday = LocalDate.of(2026, 11, 16)

        assertEquals(LocalDateTime.of(2026, 11, 16, 7, 0), ReminderTiming.nextRun(monday, 7 * 60, previousDay = false))
        assertTrue(ReminderTiming.allowed(monday, setOf(DayOfWeek.MONDAY)))
        assertFalse(ReminderTiming.allowed(monday, setOf(DayOfWeek.TUESDAY)))
    }
}
