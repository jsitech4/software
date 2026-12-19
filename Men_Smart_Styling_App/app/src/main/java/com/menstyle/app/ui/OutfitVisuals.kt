package com.menstyle.app.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.menstyle.app.data.CatalogueOutfitEntity

/** Uses an original photorealistic asset only when it exactly matches the stored outfit record. */
@Composable
fun OutfitPreview(
    outfit: CatalogueOutfitEntity,
    modifier: Modifier = Modifier,
    compact: Boolean = false,
    usePhotorealisticAsset: Boolean = true,
    testTag: String? = null
) {
    val context = LocalContext.current
    val asset = remember(outfit.id, usePhotorealisticAsset) {
        if (!usePhotorealisticAsset) 0 else context.resources.getIdentifier(
            "${outfit.id.replace('-', '_')}_realistic", "drawable", context.packageName
        )
    }
    if (asset != 0) {
        Image(
            painter = painterResource(asset),
            contentDescription = "Photorealistic flat-lay preview of ${outfit.name}",
            contentScale = ContentScale.Fit,
            modifier = modifier
                .then(if (testTag != null) Modifier.testTag(testTag) else Modifier)
                .semantics { contentDescription = "Photorealistic flat-lay preview of ${outfit.name}" }
        )
    } else {
        // This branch is only retained for legacy saved schedules that predate a bundled photo.
        // Catalogue and studio screens are deliberately restricted to exact-photo records.
        Box(
            modifier = modifier
                .background(MaterialTheme.colorScheme.surfaceVariant)
                .then(if (testTag != null) Modifier.testTag(testTag) else Modifier)
                .semantics { contentDescription = "No bundled photograph is available for ${outfit.name}" },
            contentAlignment = Alignment.Center
        ) { Text("Photo unavailable offline", style = MaterialTheme.typography.labelMedium) }
    }
}

/**
 * Exact metadata-derived offline fallback for catalogue variants without a matching photographic
 * asset, and for live Mix & Match states whose changed colours cannot truthfully use a static photo.
 */
@Composable
fun OutfitVisual(
    outfit: CatalogueOutfitEntity,
    modifier: Modifier = Modifier,
    compact: Boolean = false,
    testTag: String? = null
) {
    val visualModifier = modifier
        .then(if (testTag != null) Modifier.testTag(testTag) else Modifier)
        .semantics { contentDescription = "Original flat-lay preview of ${outfit.name}" }
    Canvas(visualModifier) {
        drawFashionBoard(
            shirtColour = colourFor(outfit.secondaryColor),
            layerColour = colourFor(outfit.primaryColor, outfit.primaryColor),
            trousersColour = colourFor(outfit.trousers, outfit.primaryColor),
            shoeColour = colourFor(outfit.shoes, outfit.primaryColor),
            beltColour = colourFor(outfit.belt, "Black"),
            tieColour = outfit.tie?.let { colourFor(it, outfit.primaryColor) },
            hasLayer = outfit.shirt.contains("sweater", true) || outfit.shirt.contains("blazer", true) || outfit.shirt.contains("sports coat", true) || outfit.shirt.contains("waistcoat", true) || outfit.shirt.contains("knitwear", true),
            hasAccessories = outfit.accessories.isNotBlank(),
            compact = compact
        )
    }
}

@Composable
fun GarmentVisual(category: String, colourName: String, modifier: Modifier = Modifier) {
    Canvas(
        modifier
            .semantics { contentDescription = "${colourName} ${category.replace('_', ' ').lowercase()} visual" }
    ) {
        val colour = colourFor(colourName)
        when {
            category.contains("FOOTWEAR", true) -> drawShoes(colour, Size(size.width * .88f, size.height * .35f), Offset(size.width * .06f, size.height * .56f))
            category.contains("TROUSER", true) || category.contains("CHINO", true) || category.contains("JEAN", true) -> drawTrousers(colour, Offset(size.width * .24f, size.height * .04f), size.width * .52f, size.height * .88f)
            category.contains("ACCESSORY", true) -> drawAccessory(colour, Offset(size.width * .5f, size.height * .48f), minOf(size.width, size.height) * .23f)
            else -> drawShirt(colour, Offset(size.width * .18f, size.height * .06f), size.width * .64f, size.height * .86f)
        }
    }
}

@Composable
fun ColourSwatch(name: String, size: Dp = 18.dp, modifier: Modifier = Modifier) {
    val colour = colourFor(name)
    Box(
        modifier
            .size(size)
            .clip(CircleShape)
            .background(colour)
            .drawBehind {
                drawCircle(Color(0x33000000), style = androidx.compose.ui.graphics.drawscope.Stroke(1.dp.toPx()))
            }
            .semantics { contentDescription = "$name colour swatch" }
    )
}

@Composable
fun ColourLabel(name: String, modifier: Modifier = Modifier) {
    Row(modifier = modifier, verticalAlignment = Alignment.CenterVertically) {
        ColourSwatch(name)
        Text(name, modifier = Modifier.padding(start = 6.dp), style = MaterialTheme.typography.labelMedium)
    }
}

/** Original instructional diagram for the dressing guide; it is deliberately an illustration, not a garment photograph. */
@Composable
fun TieTutorialVisual(modifier: Modifier = Modifier) {
    Canvas(modifier.semantics { contentDescription = "Illustrated four-step necktie knot guide" }) {
        val ink = Color(0xFF243B64)
        val accent = Color(0xFF6F2636)
        val y = size.height * .46f
        val step = size.width / 4f
        repeat(4) { index ->
            val x = step * index + step * .5f
            drawCircle(Color(0xFFF3F0EA), size.minDimension * .22f, Offset(x, y))
            drawLine(ink, Offset(x - step * .16f, y - size.height * .22f), Offset(x + step * .16f, y - size.height * .22f), 3.dp.toPx())
            drawLine(ink, Offset(x, y - size.height * .22f), Offset(x, y + size.height * .24f), 5.dp.toPx())
            when (index) {
                0 -> drawLine(accent, Offset(x - step * .16f, y - size.height * .22f), Offset(x + step * .08f, y + size.height * .02f), 5.dp.toPx())
                1 -> drawCircle(accent, 8.dp.toPx(), Offset(x, y - size.height * .10f))
                2 -> drawLine(accent, Offset(x + step * .15f, y - size.height * .18f), Offset(x - step * .04f, y + size.height * .06f), 5.dp.toPx())
                else -> { drawCircle(accent, 10.dp.toPx(), Offset(x, y - size.height * .09f)); drawLine(accent, Offset(x, y), Offset(x, y + size.height * .24f), 5.dp.toPx()) }
            }
        }
    }
}

private fun DrawScope.drawFashionBoard(
    shirtColour: Color,
    layerColour: Color,
    trousersColour: Color,
    shoeColour: Color,
    beltColour: Color,
    tieColour: Color?,
    hasLayer: Boolean,
    hasAccessories: Boolean,
    compact: Boolean
) {
    val edge = size.minDimension * .055f
    drawRoundRect(Color(0xFFF3F0EA), cornerRadius = androidx.compose.ui.geometry.CornerRadius(edge, edge))
    val boardLine = Color(0x1A202124)
    val ink = Color(0xFF202124)
    val garmentWidth = size.width * if (compact) .47f else .43f
    val shirtX = size.width * .10f
    val shirtY = size.height * .10f
    val shirtHeight = size.height * .43f
    drawShirt(shirtColour, Offset(shirtX, shirtY), garmentWidth, shirtHeight)
    if (hasLayer) drawLayer(layerColour, Offset(shirtX + garmentWidth * .08f, shirtY + shirtHeight * .03f), garmentWidth * .84f, shirtHeight * .86f)
    if (tieColour != null) drawTie(tieColour, Offset(shirtX + garmentWidth * .5f, shirtY + shirtHeight * .2f), shirtHeight * .46f)

    val trousersX = size.width * .52f
    val trousersY = size.height * .10f
    drawTrousers(trousersColour, Offset(trousersX, trousersY), size.width * .32f, size.height * .48f)
    drawBelt(beltColour, Offset(trousersX, trousersY + size.height * .08f), size.width * .32f)
    drawShoes(shoeColour, Size(size.width * .72f, size.height * .16f), Offset(size.width * .14f, size.height * .70f))

    if (hasAccessories) {
        drawAccessory(ink, Offset(size.width * .86f, size.height * .27f), size.minDimension * .055f)
        drawAccessory(Color(0xFFE9E2D0), Offset(size.width * .85f, size.height * .47f), size.minDimension * .045f)
    }
    drawRoundRect(boardLine, topLeft = Offset(edge, edge), size = Size(size.width - 2 * edge, size.height - 2 * edge), cornerRadius = androidx.compose.ui.geometry.CornerRadius(edge, edge), style = androidx.compose.ui.graphics.drawscope.Stroke(1.dp.toPx()))
}

private fun DrawScope.drawShirt(colour: Color, origin: Offset, width: Float, height: Float) {
    val path = Path().apply {
        moveTo(origin.x + width * .25f, origin.y)
        lineTo(origin.x + width * .08f, origin.y + height * .14f)
        lineTo(origin.x, origin.y + height * .43f)
        lineTo(origin.x + width * .18f, origin.y + height * .48f)
        lineTo(origin.x + width * .22f, origin.y + height)
        lineTo(origin.x + width * .78f, origin.y + height)
        lineTo(origin.x + width * .82f, origin.y + height * .48f)
        lineTo(origin.x + width, origin.y + height * .43f)
        lineTo(origin.x + width * .92f, origin.y + height * .14f)
        lineTo(origin.x + width * .75f, origin.y)
        close()
    }
    drawPath(path, colour)
    drawLine(Color(0x22000000), Offset(origin.x + width * .5f, origin.y + height * .18f), Offset(origin.x + width * .5f, origin.y + height * .89f), 1.dp.toPx())
}

private fun DrawScope.drawLayer(colour: Color, origin: Offset, width: Float, height: Float) {
    drawRoundRect(colour, origin, Size(width, height), androidx.compose.ui.geometry.CornerRadius(width * .10f, width * .10f))
    val neckline = Path().apply {
        moveTo(origin.x + width * .3f, origin.y)
        lineTo(origin.x + width * .5f, origin.y + height * .19f)
        lineTo(origin.x + width * .7f, origin.y)
        close()
    }
    drawPath(neckline, Color(0xFFF3F0EA))
}

private fun DrawScope.drawTrousers(colour: Color, origin: Offset, width: Float, height: Float) {
    val path = Path().apply {
        moveTo(origin.x, origin.y)
        lineTo(origin.x + width, origin.y)
        lineTo(origin.x + width * .86f, origin.y + height)
        lineTo(origin.x + width * .54f, origin.y + height)
        lineTo(origin.x + width * .5f, origin.y + height * .43f)
        lineTo(origin.x + width * .46f, origin.y + height)
        lineTo(origin.x + width * .14f, origin.y + height)
        close()
    }
    drawPath(path, colour)
    drawLine(Color(0x22000000), Offset(origin.x + width * .5f, origin.y), Offset(origin.x + width * .5f, origin.y + height * .43f), 1.dp.toPx())
}

private fun DrawScope.drawBelt(colour: Color, origin: Offset, width: Float) {
    drawRoundRect(colour, origin, Size(width, 5.dp.toPx()), androidx.compose.ui.geometry.CornerRadius(3.dp.toPx(), 3.dp.toPx()))
    drawRect(Color(0xFFC7A55B), Offset(origin.x + width * .47f, origin.y - 2.dp.toPx()), Size(8.dp.toPx(), 9.dp.toPx()), style = androidx.compose.ui.graphics.drawscope.Stroke(1.dp.toPx()))
}

private fun DrawScope.drawTie(colour: Color, origin: Offset, height: Float) {
    val path = Path().apply {
        moveTo(origin.x, origin.y)
        lineTo(origin.x + 10.dp.toPx(), origin.y)
        lineTo(origin.x + 8.dp.toPx(), origin.y + height * .72f)
        lineTo(origin.x + 5.dp.toPx(), origin.y + height)
        lineTo(origin.x + 2.dp.toPx(), origin.y + height * .72f)
        close()
    }
    drawPath(path, colour)
}

private fun DrawScope.drawShoes(colour: Color, dimensions: Size, origin: Offset) {
    val shoeWidth = dimensions.width * .43f
    val shoeHeight = dimensions.height
    drawRoundRect(colour, origin, Size(shoeWidth, shoeHeight), androidx.compose.ui.geometry.CornerRadius(shoeHeight * .48f, shoeHeight * .48f))
    drawRoundRect(colour, Offset(origin.x + dimensions.width * .55f, origin.y), Size(shoeWidth, shoeHeight), androidx.compose.ui.geometry.CornerRadius(shoeHeight * .48f, shoeHeight * .48f))
}

private fun DrawScope.drawAccessory(colour: Color, center: Offset, radius: Float) {
    drawCircle(colour, radius, center)
    drawCircle(Color(0xFFF3F0EA), radius * .58f, center)
    drawLine(colour, Offset(center.x - radius * 1.6f, center.y), Offset(center.x + radius * 1.6f, center.y), radius * .35f)
}

/** Maps all supported catalogue/personal colour words to true UI colours, with a neutral fallback for custom labels. */
fun colourFor(value: String, fallback: String = "Stone"): Color {
    val text = value.lowercase()
    return when {
        "midnight" in text -> Color(0xFF172341)
        "navy" in text -> Color(0xFF243B64)
        "indigo" in text -> Color(0xFF263A67)
        "charcoal" in text -> Color(0xFF3E4148)
        "black" in text -> Color(0xFF171717)
        "white" in text || "ecru" in text -> Color(0xFFF3F0E8)
        "pale blue" in text || "light blue" in text || "blue" in text -> Color(0xFF8EBDD3)
        "grey" in text || "gray" in text -> Color(0xFF89919A)
        "forest" in text -> Color(0xFF255B45)
        "olive" in text -> Color(0xFF69734A)
        "burgundy" in text || "wine" in text -> Color(0xFF6F2636)
        "camel" in text || "tan" in text -> Color(0xFFB98954)
        "brown" in text -> Color(0xFF5A3928)
        "stone" in text || "beige" in text || "cream" in text -> Color(0xFFC7B69E)
        "green" in text -> Color(0xFF4F7D57)
        "red" in text -> Color(0xFFB23A3A)
        else -> if (fallback != value) colourFor(fallback, fallback) else Color(0xFF9A9286)
    }
}
