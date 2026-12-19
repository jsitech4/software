package com.menstyle.app.data

/**
 * Versioned local content manifest. Every preview is drawn from these exact colour labels;
 * no external photograph or unlicensed asset is bundled.
 */
object CatalogueContent {
    const val manifestVersion = "2026.12.02-31"
    private val photorealisticPreviewIds = setOf(
        "executive-suit-navy", "executive-suit-charcoal", "executive-suit-midnight", "executive-suit-stone", "executive-suit-camel", "executive-suit-indigo", "executive-suit-black",
        "executive-suit-olive", "executive-suit-forest", "executive-suit-burgundy",
        "sweater-office-forest", "sweater-office-navy", "sweater-office-olive", "sweater-office-charcoal", "sweater-office-midnight", "sweater-office-stone", "sweater-office-burgundy", "sweater-office-camel", "sweater-office-indigo", "sweater-office-black", "smart-chino-stone", "smart-chino-navy", "smart-chino-charcoal", "smart-chino-midnight", "smart-chino-olive", "smart-chino-forest", "smart-chino-burgundy", "smart-chino-camel", "smart-chino-indigo", "smart-chino-black",
        "polo-friday-navy", "polo-friday-black", "polo-friday-stone", "polo-friday-charcoal", "polo-friday-midnight", "polo-friday-olive", "polo-friday-forest", "polo-friday-burgundy", "polo-friday-camel", "polo-friday-indigo", "traditional-navy", "traditional-charcoal", "traditional-midnight", "traditional-forest",
        "boardroom-black", "boardroom-navy", "boardroom-stone", "boardroom-charcoal", "boardroom-midnight", "boardroom-olive", "boardroom-forest", "boardroom-burgundy", "boardroom-camel", "blazer-denim-black", "blazer-denim-navy",
        "weekend-jacket-camel", "church-black", "church-stone", "wedding-black", "wedding-navy",
        "reference-olive-knit-cream", "reference-grey-knit-charcoal",
        "reference-burgundy-knit-cream", "reference-navy-blazer-cream",
        "reference-camel-blazer-navy"
    )
    private data class Variant(val id: String, val colour: String, val trousers: String, val shoes: String, val belt: String)
    private val variants = listOf(
        Variant("navy", "Navy", "Charcoal trousers", "Black Oxfords", "Black leather belt"), Variant("charcoal", "Charcoal", "Navy trousers", "Black Derbies", "Black leather belt"),
        Variant("midnight", "Midnight blue", "Grey trousers", "Black Oxfords", "Black leather belt"), Variant("stone", "Stone", "Navy chinos", "Dark brown loafers", "Dark brown leather belt"),
        Variant("olive", "Olive", "Ecru chinos", "Dark brown brogues", "Dark brown leather belt"), Variant("forest", "Forest green", "Charcoal trousers", "Dark brown Oxfords", "Dark brown leather belt"),
        Variant("burgundy", "Burgundy", "Charcoal trousers", "Black monk straps", "Black leather belt"), Variant("camel", "Camel", "Dark indigo jeans", "Dark brown Chelsea boots", "Dark brown leather belt"),
        Variant("indigo", "Dark indigo", "Stone chinos", "White minimal sneakers", "Dark brown leather belt"), Variant("black", "Black", "Grey tailored trousers", "Black loafers", "Black leather belt")
    )
    private data class Template(val id:String, val name:String, val shirt:String, val occasion:String, val fabric:String, val pattern:String, val tie:String?, val accessories:String, val collection:String, val jeans:Boolean=false, val tieRequired:Boolean=false)
    private val templates = listOf(
        Template("executive-suit", "Executive suit", "White poplin dress shirt", "Client meeting", "Worsted wool", "Plain", "Burgundy silk tie", "White linen pocket square; steel watch", "formal", false, true),
        Template("boardroom", "Boardroom precision", "Pale blue Oxford shirt with tailored blazer", "Executive office", "Wool twill", "Plain", "Navy knit tie", "Silver tie bar; black socks", "formal", false, true),
        Template("sweater-office", "Layered office", "Pale blue Oxford shirt with V-neck sweater", "Office", "Merino wool", "Plain", null, "Brown leather watch; tonal socks", "office"),
        Template("smart-chino", "Smart chino", "Light blue casual shirt", "Business smart casual", "Cotton twill", "Fine stripe", null, "Leather watch; ribbed socks", "office"),
        Template("polo-friday", "Polished polo", "Fine-pique polo shirt", "Casual Friday", "Cotton pique", "Plain", null, "Minimal watch; no-show socks", "casual", true),
        Template("blazer-denim", "Blazer and denim", "White crew-neck T-shirt with blazer", "Dinner", "Wool blend", "Plain", null, "Pocket square; leather bracelet", "smart-casual", true),
        Template("weekend-jacket", "Weekend jacket", "Textured knitwear", "Weekend", "Cotton knit", "Textured", null, "Canvas strap watch; wool socks", "smart-casual", true),
        Template("traditional", "Traditional occasion", "Tailored senator/kaftan top", "Traditional special occasion", "Cotton jacquard", "Subtle weave", null, "Traditional cap; dress watch", "traditional"),
        Template("church", "Refined church", "Checked dress shirt with sports coat", "Church", "Wool hopsack", "Small check", null, "Pocket square; leather watch", "occasion"),
        Template("wedding", "Wedding guest", "White dress shirt with waistcoat", "Wedding", "Wool blend", "Plain", "Muted silk tie", "Cufflinks; pocket square; polished socks", "occasion", false, true)
    )

    private val referenceLooks = listOf(
        CatalogueOutfitEntity(
            "reference-olive-knit-cream", "Olive knit and cream", "White Oxford shirt with olive V-neck sweater",
            "Cream tailored chinos", "Dark brown cap-toe Derbies", "Dark brown leather belt", null, "Office", false, false,
            "Olive", "White", "Merino wool and cotton", "Plain", "Brown leather watch; olive ribbed socks", "Mild", "office",
            "ORIGINAL_GENERATED_PHOTOREALISTIC_FLATLAY"
        ),
        CatalogueOutfitEntity(
            "reference-grey-knit-charcoal", "Grey knit and charcoal", "Pale blue Oxford shirt with grey V-neck sweater",
            "Charcoal tailored trousers", "Black cap-toe Oxfords", "Black leather belt", null, "Office", false, false,
            "Grey", "Pale blue", "Merino wool and cotton", "Plain", "Black leather watch; charcoal ribbed socks", "Mild", "office",
            "ORIGINAL_GENERATED_PHOTOREALISTIC_FLATLAY"
        ),
        CatalogueOutfitEntity(
            "reference-burgundy-knit-cream", "Burgundy knit and cream", "White Oxford shirt with burgundy V-neck sweater",
            "Cream tailored chinos", "Dark brown penny loafers", "Dark brown leather belt", null, "Office", false, false,
            "Burgundy", "White", "Merino wool and cotton", "Plain", "Brown leather watch; burgundy ribbed socks", "Mild", "office",
            "ORIGINAL_GENERATED_PHOTOREALISTIC_FLATLAY"
        ),
        CatalogueOutfitEntity(
            "reference-navy-blazer-cream", "Navy blazer and cream", "White dress shirt with navy blazer",
            "Cream tailored trousers", "Dark brown penny loafers", "Dark brown leather belt", null, "Business smart casual", false, false,
            "Navy", "White", "Wool and cotton", "Plain", "White pocket square; brown leather watch; navy socks", "Mild", "smart-casual",
            "ORIGINAL_GENERATED_PHOTOREALISTIC_FLATLAY"
        ),
        CatalogueOutfitEntity(
            "reference-camel-blazer-navy", "Camel blazer and navy", "White dress shirt with camel blazer",
            "Navy pinstripe tailored trousers", "Dark brown penny loafers", "Dark brown leather belt", null, "Dinner", false, false,
            "Camel", "White", "Wool blend", "Pinstripe", "White pocket square; brown leather watch; navy socks", "Mild", "smart-casual",
            "ORIGINAL_GENERATED_PHOTOREALISTIC_FLATLAY"
        )
    )

    val looks: List<CatalogueOutfitEntity> = templates.flatMap { template -> variants.map { variant ->
        val id = "${template.id}-${variant.id}"
        // Prevent a casual sneaker/denim variant being published as a suit or
        // wedding look, while retaining the original colour-family variants.
        val formalCollection = template.collection in setOf("formal", "office", "occasion")
        val shirt = if (template.id == "sweater-office") "Pale blue Oxford shirt with V-neck sweater" else template.shirt
        val trousers = when {
            template.id == "smart-chino" && variant.id == "stone" -> "Stone chinos"
            template.id == "traditional" && variant.id == "forest" -> "Forest green tailored trousers"
            template.jeans -> "Dark indigo jeans"
            variant.trousers.contains("jeans", true) -> "Tailored ${variant.colour.lowercase()} trousers"
            else -> variant.trousers
        }
        val shoes = when {
            template.id == "polo-friday" && variant.id == "navy" -> "White minimal sneakers"
            template.id == "traditional" && variant.id == "forest" -> "Dark brown loafers"
            template.id == "executive-suit" && variant.id == "camel" -> "Dark brown Oxfords"
            formalCollection && variant.shoes.contains("sneaker", true) -> "Black Oxfords"
            else -> variant.shoes
        }
        val belt = when {
            template.id == "polo-friday" && variant.id == "navy" -> "Dark brown leather belt"
            formalCollection && variant.shoes.contains("sneaker", true) -> "Black leather belt"
            else -> variant.belt
        }
        val shirtColour = when {
            shirt.contains("pale blue", true) -> "Pale blue"
            shirt.contains("light blue", true) -> "Light blue"
            shirt.contains("white", true) -> "White"
            template.id in setOf("polo-friday", "weekend-jacket", "traditional") -> variant.colour
            else -> "White"
        }
        val accessories = if (template.id == "sweater-office" && variant.id in setOf("charcoal", "midnight")) {
            "Black leather watch; tonal socks"
        } else template.accessories
        CatalogueOutfitEntity(id, "${variant.colour} ${template.name}", shirt, trousers, shoes, belt, template.tie, template.occasion, template.jeans, template.tieRequired, variant.colour, shirtColour, template.fabric, template.pattern, accessories, if (template.collection == "traditional") "Warm" else "Mild", template.collection, if (id in photorealisticPreviewIds) "ORIGINAL_GENERATED_PHOTOREALISTIC_FLATLAY" else "ORIGINAL_PROGRAMMATIC_FLATLAY")
    } } + referenceLooks

    fun validate(looks: List<CatalogueOutfitEntity>): List<String> = buildList {
        if (looks.size < 100) add("Catalogue requires at least 100 looks.")
        if (looks.map { it.id }.distinct().size != looks.size) add("Catalogue IDs must be unique.")
        if (looks.any { it.name.isBlank() || it.shirt.isBlank() || it.trousers.isBlank() || it.shoes.isBlank() || it.belt.isBlank() }) add("Every look needs core garment components.")
        if (looks.any { it.requiresTie && it.tie.isNullOrBlank() }) add("Tie-required looks must declare a tie.")
        if (looks.map { it.collectionId }.toSet().size < 6) add("Catalogue needs broad occasion coverage.")
        val supportedPreviewKinds = setOf("ORIGINAL_PROGRAMMATIC_FLATLAY", "ORIGINAL_GENERATED_PHOTOREALISTIC_FLATLAY")
        if (looks.any { it.previewKind !in supportedPreviewKinds }) add("Preview provenance must be original local artwork.")
    }
}
