package com.menstyle.app.domain

import com.menstyle.app.data.GarmentEntity

data class WeatherAdvice(val suitable: Boolean, val reason: String)
object WeatherStyling {
    fun assess(condition: String, temperatureC: Double?, fabric: String, category: String): WeatherAdvice = when {
        condition.equals("RAIN", true) && category == "FOOTWEAR" -> WeatherAdvice(true, "Choose water-resistant footwear and allow drying time.")
        condition.equals("RAIN", true) && fabric.contains("linen", true) -> WeatherAdvice(false, "Linen is less suitable for persistent rain.")
        (condition.equals("HOT", true) || (temperatureC ?: 99.0) >= 30.0) && (fabric.contains("wool", true) || category == "OUTERWEAR") -> WeatherAdvice(false, "This layer may be too warm for current heat.")
        (condition.equals("COOL", true) || (temperatureC ?: 99.0) <= 18.0) && (category == "T_SHIRT" || category == "POLO") -> WeatherAdvice(false, "Add knitwear or an outer layer for cooler conditions.")
        else -> WeatherAdvice(true, "Suitable for the selected manual weather.")
    }
    fun eventDressCode(eventType: String) = when (eventType.uppercase()) {
        "CORPORATE_MEETING", "INTERVIEW", "CONFERENCE" -> "PROFESSIONAL"
        "WEDDING", "CHURCH", "FORMAL_CEREMONY" -> "FORMAL"
        else -> "SMART_CASUAL"
    }
}

object PackingPlanner {
    fun select(garments: List<GarmentEntity>, days: Int, condition: String): List<GarmentEntity> {
        val ready = garments.filter { it.availability == "CLEAN" && it.condition != "NEEDS_REPAIR" }
        val order = listOf("DRESS_SHIRT", "CASUAL_SHIRT", "POLO", "KNITWEAR", "TROUSERS", "CHINOS", "JEANS", "FOOTWEAR", "ACCESSORY", "OUTERWEAR")
        val needed = (days.coerceIn(1, 14) + 2).coerceAtMost(12)
        return ready.sortedWith(compareBy<GarmentEntity> { order.indexOf(it.category).let { n -> if (n < 0) 99 else n } }.thenBy { it.name })
            .filter { WeatherStyling.assess(condition, null, it.fabric, it.category).suitable }
            .take(needed)
    }
}
