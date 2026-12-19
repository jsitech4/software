package com.menstyle.app.domain

import com.menstyle.app.data.GarmentEntity
import com.menstyle.app.data.GarmentWearEventEntity
import com.menstyle.app.data.BudgetEntity
import com.menstyle.app.data.ShoppingWishEntity

data class GarmentInsight(val garment: GarmentEntity, val wears: Int, val costPerWearMinor: Long?, val rotationLabel: String)
data class EssentialRecommendation(val name: String, val category: String, val combinationsEnabled: Int, val reason: String)
data class BudgetInsight(val budget: BudgetEntity, val committedMinor: Long, val remainingMinor: Long)

/** Deterministic local calculations. Prices are never inferred: unknown is represented as null. */
object WardrobeAnalytics {
    fun insights(garments: List<GarmentEntity>, wears: List<GarmentWearEventEntity>): List<GarmentInsight> {
        val count = wears.groupingBy { it.garmentId }.eachCount()
        val average = if (garments.isEmpty()) 0.0 else count.values.sum().toDouble() / garments.size
        return garments.sortedBy { it.name }.map { garment ->
            val uses = count[garment.id] ?: 0
            val label = when {
                uses == 0 -> "Unworn"
                uses <= 1 -> "Underused"
                uses >= maxOf(6, (average * 2).toInt()) -> "High rotation"
                else -> "Balanced"
            }
            GarmentInsight(garment, uses, garment.purchaseCostMinor?.takeIf { uses > 0 }?.div(uses), label)
        }
    }

    fun capsule(garments: List<GarmentEntity>, maxItems: Int = 12): List<GarmentEntity> {
        val ready = garments.filter { it.availability == "CLEAN" && it.condition != "NEEDS_REPAIR" }
        val priority = listOf("DRESS_SHIRT", "CASUAL_SHIRT", "POLO", "KNITWEAR", "TROUSERS", "CHINOS", "JEANS", "BLAZER", "FOOTWEAR", "ACCESSORY")
        return ready.sortedWith(compareBy<GarmentEntity> { priority.indexOf(it.category).let { index -> if (index < 0) 99 else index } }
            .thenByDescending { neutralScore(it.primaryColor) }.thenBy { it.name }).take(maxItems)
    }

    fun essentials(garments: List<GarmentEntity>): List<EssentialRecommendation> {
        val usable = garments.filter { it.availability == "CLEAN" && it.condition != "NEEDS_REPAIR" }
        val tops = usable.count { it.category in setOf("DRESS_SHIRT", "CASUAL_SHIRT", "POLO", "KNITWEAR") }
        val bottoms = usable.count { it.category in setOf("TROUSERS", "CHINOS", "JEANS") }
        val shoes = usable.count { it.category == "FOOTWEAR" }
        val belts = usable.count { it.category == "ACCESSORY" && it.name.contains("belt", true) }
        fun missing(category: String, name: String, present: Boolean, enabled: Int, reason: String) =
            if (present) null else EssentialRecommendation(name, category, enabled.coerceAtLeast(1), reason)
        return listOfNotNull(
            missing("DRESS_SHIRT", "White dress shirt", usable.any { it.category == "DRESS_SHIRT" && it.primaryColor.contains("white", true) }, bottoms * shoes * belts, "Completes formal and office combinations."),
            missing("TROUSERS", "Charcoal tailored trousers", usable.any { it.category == "TROUSERS" }, tops * shoes * belts, "Adds a versatile professional lower garment."),
            missing("FOOTWEAR", "Brown leather dress shoes", shoes > 0, tops * bottoms * belts, "Required for complete owned-outfit combinations."),
            missing("ACCESSORY", "Brown leather belt", belts > 0, tops * bottoms * shoes, "Completes shoe-and-belt compatible combinations."),
            missing("BLAZER", "Navy blazer", usable.any { it.category == "BLAZER" }, tops * bottoms * shoes, "Adds smart-casual layering options.")
        ).sortedWith(compareByDescending<EssentialRecommendation> { it.combinationsEnabled }.thenBy { it.name })
    }

    fun budgets(budgets: List<BudgetEntity>, wishes: List<ShoppingWishEntity>): List<BudgetInsight> = budgets.map { budget ->
        val committed = wishes.filter { it.status == "OPEN" && it.currency == budget.currency }.sumOf { it.targetPriceMinor ?: 0L }
        BudgetInsight(budget, committed, budget.limitMinor - committed)
    }

    private fun neutralScore(colour: String) = if (listOf("navy", "white", "charcoal", "grey", "black", "brown", "stone").any { colour.contains(it, true) }) 1 else 0
}

object FabricCareGuidance {
    fun forFabric(fabric: String): String = when {
        fabric.contains("wool", true) || fabric.contains("merino", true) -> "Wool: air between wears; hand-wash cold or use a professional cleaner; dry flat."
        fabric.contains("linen", true) -> "Linen: wash cool, reshape while damp, and iron with steam."
        fabric.contains("silk", true) -> "Silk: use a professional cleaner or hand-wash only when the garment label permits it."
        fabric.contains("leather", true) || fabric.contains("suede", true) -> "Leather or suede: brush or condition as appropriate; use a specialist cleaner for staining."
        fabric.contains("cotton", true) -> "Cotton: follow its care label; wash cool and iron while slightly damp if needed."
        else -> "Check the garment care label; record a care task before making it unavailable."
    }
}
