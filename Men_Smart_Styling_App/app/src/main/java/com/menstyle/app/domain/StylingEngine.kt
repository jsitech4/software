package com.menstyle.app.domain

/** Metadata is supplied locally; the engine makes no prediction or network call. */
enum class StylingMode { PROFESSIONAL, SMART_CREATIVE }
enum class RuleSeverity { HARD, SOFT }
enum class Formality { CASUAL, SMART_CASUAL, BUSINESS, FORMAL }

data class OutfitDefinition(
    val id: String,
    val name: String,
    val shirt: String,
    val trousers: String,
    val shoes: String,
    val belt: String,
    val tie: String? = null,
    val occasion: String,
    val includesJeans: Boolean = false,
    val requiresTie: Boolean = false,
    val primaryColor: String = "Navy",
    val secondaryColor: String = "White",
    val fabric: String = "Wool",
    val pattern: String = "Plain",
    val accessories: String = "",
    val weather: String = "Mild",
    val collectionId: String = "professional",
    val tiePattern: String = "Plain",
    val fit: String = "Tailored"
)

data class DressCodeRestrictions(
    val prohibitsJeans: Boolean = false,
    val prohibitsSneakers: Boolean = false,
    val requiresTie: Boolean = false,
    val requiresJacket: Boolean = false,
    val minimumFormality: Formality = Formality.CASUAL,
    val allowedPrimaryColors: Set<String> = emptySet()
)

data class StylingRequest(
    val outfit: OutfitDefinition,
    val mode: StylingMode,
    val restrictions: DressCodeRestrictions = DressCodeRestrictions()
)

data class RuleEvaluation(
    val code: String,
    val severity: RuleSeverity,
    val message: String,
    val alternative: String
)

data class ScoreBreakdown(
    val colourHarmony: Int,
    val dressCode: Int,
    val garmentAndLayer: Int,
    val patternTextureFabric: Int,
    val footwearAccessories: Int,
    val weatherFit: Int
) {
    val total: Int get() = colourHarmony + dressCode + garmentAndLayer +
        patternTextureFabric + footwearAccessories + weatherFit
}

data class ValidationResult(
    val approved: Boolean,
    val score: Int,
    val reasons: List<String>,
    val evaluations: List<RuleEvaluation> = emptyList(),
    val alternatives: List<String> = emptyList(),
    val breakdown: ScoreBreakdown = ScoreBreakdown(0, 0, 0, 0, 0, 0)
) {
    val hardViolations get() = evaluations.filter { it.severity == RuleSeverity.HARD }
    val preferences get() = evaluations.filter { it.severity == RuleSeverity.SOFT }
}

/**
 * Versioned deterministic offline rule evaluator. HARD findings block an outfit;
 * SOFT findings are subjective preferences and only change the published rubric.
 */
class StylingEngine(val version: String = RULE_SET_VERSION) {
    fun validate(outfit: OutfitDefinition, mode: StylingMode, strictOffice: Boolean): ValidationResult =
        validate(
            StylingRequest(
                outfit,
                mode,
                if (strictOffice && mode == StylingMode.PROFESSIONAL) {
                    DressCodeRestrictions(
                        prohibitsJeans = true,
                        prohibitsSneakers = true,
                        minimumFormality = Formality.BUSINESS
                    )
                } else DressCodeRestrictions()
            )
        )

    fun validate(request: StylingRequest): ValidationResult {
        val outfit = request.outfit
        val restrictions = request.restrictions
        val findings = mutableListOf<RuleEvaluation>()
        fun finding(code: String, severity: RuleSeverity, message: String, alternative: String) {
            findings += RuleEvaluation(code, severity, message, alternative)
        }
        fun hard(code: String, message: String, alternative: String) =
            finding(code, RuleSeverity.HARD, message, alternative)
        fun soft(code: String, message: String, alternative: String) =
            finding(code, RuleSeverity.SOFT, message, alternative)

        if (outfit.shirt.isBlank() || outfit.trousers.isBlank()) {
            hard("CORE_COMPONENTS", "A complete look needs a top and lower garment.", "Choose both a top and trousers before validating.")
        }
        if (outfit.shoes.isBlank() || outfit.belt.isBlank()) {
            hard("FINISHING_COMPONENTS", "Complete looks require footwear and a belt.", "Add suitable footwear and a coordinating belt.")
        }

        val top = outfit.shirt.lowercase()
        val shoe = outfit.shoes.lowercase()
        val belt = outfit.belt.lowercase()
        val occasion = outfit.occasion.lowercase()
        val isFormalLook = outfit.name.contains("suit", true) || outfit.collectionId in setOf("formal", "occasion")
        val hasJacket = listOf(top, outfit.name.lowercase(), outfit.accessories.lowercase()).any {
            it.contains("blazer") || it.contains("jacket") || it.contains("sports coat") ||
                it.contains("waistcoat") || it.contains("suit")
        }
        val hasPolo = top.contains("polo")
        val hasTee = top.contains("t-shirt") || top.contains("t shirt") || top.contains("crew-neck")
        val hasSneakers = shoe.contains("sneaker") || shoe.contains("trainer")
        val needsTie = outfit.requiresTie || restrictions.requiresTie ||
            (request.mode == StylingMode.PROFESSIONAL && (occasion.contains("meeting") || occasion.contains("boardroom")))

        if (needsTie && outfit.tie.isNullOrBlank()) hard("TIE_REQUIRED", "This dress code requires a tie.", "Add a restrained silk or knit tie that coordinates with the shirt.")
        if (!outfit.tie.isNullOrBlank() && hasPolo) hard("POLO_TIE_CONFLICT", "A polo shirt and tie are not a professional combination.", "Use a dress shirt with the tie, or remove the tie for a polished polo look.")
        if (isFormalLook && (hasPolo || hasTee)) hard("FORMAL_TOP_CONFLICT", "A formal look needs a collared dress shirt rather than a polo or T-shirt.", "Use a white or pale-blue dress shirt for this formal layer.")
        if (restrictions.prohibitsJeans && outfit.includesJeans) hard("JEANS_PROHIBITED", "Jeans are blocked by this strict dress code.", "Swap to tailored trousers or chinos.")
        if (restrictions.prohibitsSneakers && hasSneakers) hard("SNEAKERS_PROHIBITED", "Sneakers are blocked by this strict dress code.", "Use polished Oxfords, Derbies, loafers, or brogues.")
        if (restrictions.requiresJacket && !hasJacket) hard("JACKET_REQUIRED", "This dress code requires a jacket or tailored layer.", "Add a blazer, sports coat, or suit jacket.")
        if (formalityOf(outfit) < restrictions.minimumFormality) hard("FORMALITY_TOO_LOW", "This look is below the minimum formality for the occasion.", "Choose tailored trousers and more formal leather footwear.")
        if (restrictions.allowedPrimaryColors.isNotEmpty() && restrictions.allowedPrimaryColors.none { it.equals(outfit.primaryColor, true) }) {
            hard("COLOUR_RESTRICTED", outfit.primaryColor + " is not allowed by this dress code.", "Choose one of: " + restrictions.allowedPrimaryColors.sorted().joinToString() + ".")
        }
        if (isLeatherShoe(shoe) && !leatherColoursCoordinate(shoe, belt)) {
            hard("BELT_SHOE_MISMATCH", "Belt and leather footwear should coordinate.", "Match black shoes with a black belt, or brown shoes with a brown belt.")
        }

        val loudTop = isLoudPattern(outfit.pattern) || top.contains("graphic")
        val loudTie = isLoudPattern(outfit.tiePattern) || (outfit.tie ?: "").contains("bold", true)
        if (loudTop && loudTie) {
            finding(
                "COMPETING_PATTERNS",
                if (request.mode == StylingMode.PROFESSIONAL) RuleSeverity.HARD else RuleSeverity.SOFT,
                "The shirt and tie both use statement patterns.",
                "Keep one statement pattern and make the other piece plain or subtly textured."
            )
        }
        if (hasTee && request.mode == StylingMode.PROFESSIONAL && !hasJacket) soft("UNSTRUCTURED_LAYER", "A T-shirt without a tailored layer reads casual for professional mode.", "Add a blazer or choose a collared shirt.")
        if (outfit.fit.contains("oversized", true) && request.mode == StylingMode.PROFESSIONAL) soft("FIT_PREFERENCE", "An oversized fit is a creative preference, not a dress-code breach.", "Prefer a tailored or regular fit for a sharper professional silhouette.")
        if (outfit.weather.contains("hot", true) && outfit.fabric.contains("wool", true)) soft("WARM_WEATHER_FABRIC", "Wool may feel warm in the declared weather.", "Consider linen, cotton, or a lighter wool weave.")
        if (outfit.accessories.isBlank()) soft("ACCESSORY_FINISH", "The look has no declared finishing accessory.", "A watch, pocket square, or appropriate socks can complete the look.")
        if (!coloursHarmonise(outfit.primaryColor, outfit.secondaryColor)) soft("COLOUR_HARMONY", "The declared colours need a deliberate contrast check.", "Use a neutral shirt or choose a more closely related accent colour.")

        val hard = findings.any { it.severity == RuleSeverity.HARD }
        val softCount = findings.count { it.severity == RuleSeverity.SOFT }
        val breakdown = ScoreBreakdown(
            if (findings.any { it.code == "COLOUR_HARMONY" }) 14 else 20,
            if (hard && findings.any { it.code in DRESS_CODE_RULES }) 0 else 25,
            if (hard && findings.any { it.code in GARMENT_RULES }) 0 else 18,
            if (findings.any { it.code == "COMPETING_PATTERNS" }) 7 else 12,
            if (findings.any { it.code in setOf("BELT_SHOE_MISMATCH", "FINISHING_COMPONENTS") }) 0 else if (findings.any { it.code == "ACCESSORY_FINISH" }) 8 else 12,
            (13 - findings.count { it.code in setOf("WARM_WEATHER_FABRIC", "FIT_PREFERENCE") } * 3).coerceAtLeast(5)
        )
        val score = if (hard) 0 else (breakdown.total - softCount).coerceIn(0, 100)
        val reasons = if (findings.isEmpty()) listOf("Approved by deterministic rule set " + version + ".")
        else findings.map { "[" + it.severity + "] " + it.message }
        return ValidationResult(!hard, score, reasons, findings, findings.map { it.alternative }.distinct(), breakdown)
    }

    private fun formalityOf(outfit: OutfitDefinition): Formality {
        val top = outfit.shirt.lowercase()
        val shoe = outfit.shoes.lowercase()
        return when {
            outfit.collectionId in setOf("formal", "occasion") || outfit.requiresTie -> Formality.FORMAL
            outfit.includesJeans || shoe.contains("sneaker") || top.contains("polo") || top.contains("t-shirt") -> Formality.SMART_CASUAL
            top.contains("shirt") && listOf("oxford", "derby", "derbie", "loafer", "brogue", "monk", "chelsea").any(shoe::contains) -> Formality.BUSINESS
            else -> Formality.CASUAL
        }
    }

    private fun isLeatherShoe(shoe: String) = listOf("oxford", "derby", "brogue", "loafer", "monk", "chelsea").any(shoe::contains)
    private fun leatherColoursCoordinate(shoe: String, belt: String) = when {
        shoe.contains("black") -> belt.contains("black")
        shoe.contains("brown") || shoe.contains("tan") -> belt.contains("brown") || belt.contains("tan")
        else -> true
    }
    private fun isLoudPattern(value: String) = listOf("bold", "large", "graphic", "animal", "loud").any(value.lowercase()::contains)
    private fun coloursHarmonise(primary: String, secondary: String): Boolean {
        val neutral = setOf("white", "black", "grey", "gray", "charcoal", "navy", "midnight", "stone", "ecru", "camel", "brown", "indigo")
        return neutral.any { primary.contains(it, true) || secondary.contains(it, true) } || primary.equals(secondary, true)
    }

    companion object {
        const val RULE_SET_VERSION = "2.0.0"
        private val DRESS_CODE_RULES = setOf("TIE_REQUIRED", "JEANS_PROHIBITED", "SNEAKERS_PROHIBITED", "JACKET_REQUIRED", "FORMALITY_TOO_LOW", "COLOUR_RESTRICTED")
        private val GARMENT_RULES = setOf("CORE_COMPONENTS", "FINISHING_COMPONENTS", "POLO_TIE_CONFLICT", "FORMAL_TOP_CONFLICT", "BELT_SHOE_MISMATCH", "COMPETING_PATTERNS")
    }
}
