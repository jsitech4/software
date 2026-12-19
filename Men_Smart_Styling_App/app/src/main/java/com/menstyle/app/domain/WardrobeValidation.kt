package com.menstyle.app.domain

enum class GarmentCategory {
    DRESS_SHIRT, CASUAL_SHIRT, POLO, T_SHIRT, KNITWEAR, JACKET, BLAZER, SUIT,
    TROUSERS, CHINOS, JEANS, SHORTS, OUTERWEAR, TRADITIONAL_ATTIRE, FOOTWEAR, ACCESSORY
}

data class NewGarmentInput(val name: String, val category: GarmentCategory, val colour: String)

data class GarmentDraft(
    val id: String? = null,
    val name: String,
    val category: GarmentCategory,
    val colour: String,
    val fabric: String = "",
    val pattern: String = "",
    val sizeLabel: String = "",
    val fit: String = "",
    val condition: String = "GOOD",
    val availability: String = "CLEAN",
    val brand: String = "",
    val tailoringNotes: String = ""
)

object WardrobeValidation {
    fun validate(input: NewGarmentInput) {
        require(input.name.trim().length >= 2) { "A garment name must contain at least two characters." }
        require(input.colour.trim().length >= 2) { "A descriptive colour is required." }
    }
    fun validate(draft: GarmentDraft) {
        validate(NewGarmentInput(draft.name, draft.category, draft.colour))
        require(draft.availability in setOf("CLEAN", "WORN", "LAUNDRY", "IRONING", "DRY_CLEANING", "REPAIR", "SEASONAL_STORAGE", "DONATED", "UNAVAILABLE")) {
            "Choose a supported availability state."
        }
        require(draft.condition in setOf("NEW", "GOOD", "WORN", "NEEDS_REPAIR")) {
            "Choose a supported condition."
        }
    }
}

data class DuplicateCandidate(val garmentId: String, val explanation: String)

/** Conservative duplicate hint; it never deletes or merges garments automatically. */
object WardrobeDuplicateDetector {
    fun find(draft: GarmentDraft, garments: List<com.menstyle.app.data.GarmentEntity>): List<DuplicateCandidate> {
        val normalName = draft.name.normalized()
        return garments.filter { it.id != draft.id }.mapNotNull { garment ->
            val sameCategory = garment.category == draft.category.name
            val sameColour = garment.primaryColor.normalized() == draft.colour.normalized()
            val sameName = garment.name.normalized() == normalName
            if (sameCategory && (sameName || sameColour)) {
                DuplicateCandidate(garment.id, "Same " + draft.category.name.lowercase().replace('_', ' ') + " and " + if (sameName) "similar name" else "colour")
            } else null
        }
    }
    private fun String.normalized() = lowercase().filter(Char::isLetterOrDigit)
}
