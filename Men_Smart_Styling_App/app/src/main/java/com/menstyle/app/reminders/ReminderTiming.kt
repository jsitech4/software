package com.menstyle.app.reminders

import java.time.DayOfWeek
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.LocalTime

object ReminderTiming {
    fun nextRun(date: LocalDate, minuteOfDay: Int, previousDay: Boolean): LocalDateTime {
        val targetDate = if (previousDay) date.minusDays(1) else date
        return targetDate.atTime(LocalTime.of(minuteOfDay / 60, minuteOfDay % 60))
    }
    fun allowed(date: LocalDate, weekdays: Set<DayOfWeek>) = date.dayOfWeek in weekdays
}
