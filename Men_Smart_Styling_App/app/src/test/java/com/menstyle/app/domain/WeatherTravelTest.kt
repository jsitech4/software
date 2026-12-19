package com.menstyle.app.domain

import com.menstyle.app.data.GarmentEntity
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class WeatherTravelTest {
    @Test fun rainAndHeatRulesGiveExplainableOfflineAdvice() {
        assertFalse(WeatherStyling.assess("RAIN", null, "Linen", "DRESS_SHIRT").suitable)
        assertFalse(WeatherStyling.assess("HOT", 33.0, "Wool", "BLAZER").suitable)
        assertTrue(WeatherStyling.assess("MILD", 24.0, "Cotton", "DRESS_SHIRT").suitable)
    }
    @Test fun packingUsesOnlyCleanWeatherSuitableGarments() {
        val items = listOf(GarmentEntity("linen", "Linen shirt", "DRESS_SHIRT", "White", fabric="Linen"), GarmentEntity("shoe", "Oxfords", "FOOTWEAR", "Brown", fabric="Leather"), GarmentEntity("dirty", "Dirty polo", "POLO", "Navy", availability="LAUNDRY"))
        val packed = PackingPlanner.select(items, 3, "RAIN")
        assertTrue(packed.none { it.id == "linen" || it.id == "dirty" })
    }
}
