package com.menstyle.app.domain

import com.menstyle.app.data.CatalogueOutfitEntity
import java.time.LocalDate

/** Stable rotation planner: valid candidates only, no random selection, no repeat inside the rotation window. */
class WeeklyPlanner(private val rotationWindowDays: Int = 2) {
    fun plan(
        start: LocalDate,
        candidates: List<CatalogueOutfitEntity>,
        existingByDate: Map<LocalDate, String>,
        eligible: (CatalogueOutfitEntity) -> Boolean
    ): Map<LocalDate, String> {
        val approved = candidates.filter(eligible).sortedBy { it.id }
        if (approved.isEmpty()) return emptyMap()
        val used = existingByDate.toMutableMap()
        return buildMap {
            repeat(7) { offset ->
                val date = start.plusDays(offset.toLong())
                // A person-picked plan is authoritative; automatic rotation fills only open dates.
                used[date]?.let { existing ->
                    put(date, existing)
                    return@repeat
                }
                val recent = (1..rotationWindowDays).mapNotNull { used[date.minusDays(it.toLong())] }.toSet()
                val pick = approved.firstOrNull { it.id !in recent }
                    ?: approved.firstOrNull { it.id != used[date.minusDays(1)] }
                    ?: approved.first()
                put(date, pick.id)
                used[date] = pick.id
            }
        }
    }
}
