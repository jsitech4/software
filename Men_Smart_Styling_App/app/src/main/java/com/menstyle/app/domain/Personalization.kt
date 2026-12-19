package com.menstyle.app.domain

import com.menstyle.app.data.CatalogueOutfitEntity

object Personalization {
    fun rank(items: List<CatalogueOutfitEntity>, favouriteColours: Set<String>, avoidedColours: Set<String>): List<CatalogueOutfitEntity> = items.sortedWith(compareByDescending<CatalogueOutfitEntity> { item ->
        val primary = item.primaryColor.lowercase(); when { primary in favouriteColours.map { it.lowercase() } -> 2; primary in avoidedColours.map { it.lowercase() } -> -2; else -> 0 }
    }.thenBy { it.name })
    fun explanation(item: CatalogueOutfitEntity, favourites: Set<String>) = if (item.primaryColor in favourites) "Ranked higher for your preferred ${item.primaryColor}." else "Ranked by styling rules; hard dress-code rules remain mandatory."
}
