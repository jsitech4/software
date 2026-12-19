package com.menstyle.app.domain

import com.menstyle.app.data.CatalogueContent
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.time.LocalDate

class WeeklyPlannerTest {
    @Test fun buildsSevenDayPlanWithoutRepeatingInsideRotationWindow() {
        val candidates = CatalogueContent.looks.take(3)
        val start = LocalDate.of(2026, 11, 16)

        val plan = WeeklyPlanner(rotationWindowDays = 2).plan(start, candidates, emptyMap()) { true }

        assertEquals(7, plan.size)
        (1..6).forEach { index ->
            val selected = plan.getValue(start.plusDays(index.toLong()))
            assertTrue(selected != plan.getValue(start.plusDays((index - 1).toLong())))
            if (index >= 2) assertTrue(selected != plan.getValue(start.plusDays((index - 2).toLong())))
        }
    }

    @Test fun preservesExistingDatesAndReturnsNoPlanWhenNothingIsEligible() {
        val start = LocalDate.of(2026, 11, 16)
        val existing = mapOf(start to "executive-suit-navy")
        val planner = WeeklyPlanner()

        val withCandidates = planner.plan(start, CatalogueContent.looks.take(3), existing) { true }
        assertEquals("executive-suit-navy", withCandidates[start])

        val plan = planner.plan(start, CatalogueContent.looks.take(3), existing) { false }

        assertTrue(plan.isEmpty())
    }
}
