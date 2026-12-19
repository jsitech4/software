package com.menstyle.app.ui

import android.Manifest
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.os.Build
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.result.PickVisualMediaRequest
import androidx.compose.foundation.Image
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.CalendarToday
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.Star
import androidx.compose.material3.Button
import androidx.compose.material3.Checkbox
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationRail
import androidx.compose.material3.NavigationRailItem
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.Alignment
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import com.menstyle.app.data.CatalogueOutfitEntity
import com.menstyle.app.reminders.ReminderScheduler
import com.menstyle.app.domain.GarmentCategory
import com.menstyle.app.domain.GarmentDraft
import com.menstyle.app.domain.GeneratedOutfit
import com.menstyle.app.domain.GenerationRequest
import com.menstyle.app.domain.GenerationSource
import com.menstyle.app.domain.WardrobeDuplicateDetector
import com.menstyle.app.domain.WardrobeAnalytics
import com.menstyle.app.domain.FabricCareGuidance
import kotlinx.serialization.Serializable
import java.io.File
import java.time.LocalDate

@Serializable private data object Home
@Serializable private data object Explore
@Serializable private data object Wardrobe
@Serializable private data object StyleMe
@Serializable private data object Planner
@Serializable private data object Settings
@Serializable private data object CareAnalytics
@Serializable private data object WeatherTravel
@Serializable private data object Guides
@Serializable private data object BackupPrivacy
@Serializable private data object PhotoAssessment

private data class TopLevelDestination<T : Any>(val route: T, val label: String)

private val topLevelDestinations = listOf(
    TopLevelDestination(Home, "Home"),
    TopLevelDestination(Explore, "Explore"),
    TopLevelDestination(Wardrobe, "Wardrobe"),
    TopLevelDestination(StyleMe, "Style Me"),
    TopLevelDestination(Planner, "Planner")
)

private fun navigationIcon(route: Any): ImageVector = when (route) {
    Home -> Icons.Filled.Home
    Explore -> Icons.Filled.Search
    Wardrobe -> Icons.Filled.Person
    StyleMe -> Icons.Filled.Star
    Planner -> Icons.Filled.CalendarToday
    else -> Icons.Filled.Home
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun MenStyleApp(viewModel: MenStyleViewModel = viewModel()) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    val navController = rememberNavController()
    val currentDestination by navController.currentBackStackEntryAsState()
    val context = LocalContext.current
    val notificationPermission = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { }
    val currentRoute = currentDestination?.destination?.route.orEmpty()
    val selectedRoute: (Any) -> Boolean = { currentRoute == it::class.qualifiedName }

    BoxWithConstraints(modifier = Modifier.fillMaxSize()) {
        val useRail = maxWidth >= 720.dp
        Row(modifier = Modifier.fillMaxSize()) {
            if (useRail) {
                NavigationRail(header = { Text("MenStyle", modifier = Modifier.padding(12.dp), style = MaterialTheme.typography.titleMedium) }) {
                    topLevelDestinations.forEach { destination ->
                        NavigationRailItem(
                            selected = selectedRoute(destination.route),
                            onClick = { navController.navigate(destination.route) { launchSingleTop = true } },
                            icon = { Icon(navigationIcon(destination.route), contentDescription = destination.label) }, label = { Text(destination.label) }
                        )
                    }
                }
            }
            Scaffold(
                modifier = Modifier.weight(1f),
                topBar = { TopAppBar(title = { Text("MenStyle") }, actions = { OutlinedButton(onClick = { navController.navigate(Settings) }) { Text("Settings") } }) },
                bottomBar = {
                    if (!useRail) NavigationBar {
                        topLevelDestinations.forEach { destination ->
                            NavigationBarItem(
                                selected = selectedRoute(destination.route),
                                onClick = { navController.navigate(destination.route) { launchSingleTop = true } },
                            icon = { Icon(navigationIcon(destination.route), contentDescription = destination.label) }, label = { Text(destination.label) }
                            )
                        }
                    }
                }
            ) { padding ->
                Surface(modifier = Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
                    NavHost(
                        navController = navController, startDestination = Home, modifier = Modifier.padding(padding),
                        enterTransition = { fadeIn() + slideInHorizontally { it / 12 } }, exitTransition = { fadeOut() + slideOutHorizontally { -it / 12 } },
                        popEnterTransition = { fadeIn() + slideInHorizontally { -it / 12 } }, popExitTransition = { fadeOut() + slideOutHorizontally { it / 12 } }
                    ) {
                        composable<Home> { HomeScreen(state, { navController.navigate(Explore) }, { navController.navigate(Planner) }) }
                        composable<Explore> { ExploreScreen(state, viewModel) }
                        composable<Wardrobe> { WardrobeScreen(state, viewModel) }
                        composable<StyleMe> { StyleMeScreen(state, viewModel) }
                        composable<Planner> { PlannerScreen(state, viewModel) }
                        composable<Settings> { SettingsScreen(state, viewModel, {
                            if (Build.VERSION.SDK_INT >= 33) notificationPermission.launch(Manifest.permission.POST_NOTIFICATIONS)
                        }, { navController.navigate(CareAnalytics) }, { navController.navigate(WeatherTravel) }, { navController.navigate(Guides) }, { navController.navigate(BackupPrivacy) }, { navController.navigate(PhotoAssessment) }) }
                        composable<CareAnalytics> { CareAnalyticsScreen(state, viewModel) }
                        composable<WeatherTravel> { WeatherTravelScreen(state, viewModel) }
                        composable<Guides> { GuidesScreen() }
                        composable<BackupPrivacy> { BackupPrivacyScreen(state, viewModel) }
                        composable<PhotoAssessment> { PhotoAssessmentScreen(state, viewModel) }
                    }
                }
            }
        }
    }
}

@Composable
private fun ContentList(content: androidx.compose.foundation.lazy.LazyListScope.() -> Unit) {
    Box(
        modifier = Modifier.fillMaxSize(),
        contentAlignment = Alignment.TopCenter
    ) {
        LazyColumn(
            modifier = Modifier.fillMaxSize().widthIn(max = 960.dp),
            contentPadding = PaddingValues(horizontal = 16.dp, vertical = 20.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp),
            content = content
        )
    }
}

@Composable
private fun HomeScreen(state: MenStyleUiState, onExplore: () -> Unit, onPlanner: () -> Unit) = ContentList {
    item { Heading("Today, considered") }
    item { Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.primaryContainer)) { Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text(if (state.strictOffice) "Professional mode is active" else "Smart Creative mode is active", style = MaterialTheme.typography.titleLarge)
        Text("Rules are checked before you save or schedule a look.")
        Text("${state.catalogue.size} exact offline-photo looks are ready to browse.", style = MaterialTheme.typography.bodyMedium)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) { Button(onClick = onExplore) { Text("Browse looks") }; OutlinedButton(onClick = onPlanner) { Text("View plan") } }
    } } }
    item { Text("Your plan", style = MaterialTheme.typography.titleLarge, modifier = Modifier.semantics { heading() }) }
    if (state.scheduled.isEmpty()) item { EmptyState("Nothing is scheduled yet", "Save a look, then assign it to a day.") }
    else items(state.scheduled, key = { it.dateIso }) { scheduled -> ScheduleCard(scheduled.dateIso, scheduledName(state, scheduled.savedOutfitId), scheduledOutfit(state, scheduled.savedOutfitId)) }
}

@Composable
private fun ExploreScreen(state: MenStyleUiState, viewModel: MenStyleViewModel) {
    val featuredIds = setOf(
        "reference-olive-knit-cream", "reference-grey-knit-charcoal", "reference-burgundy-knit-cream",
        "reference-navy-blazer-cream", "reference-camel-blazer-navy"
    )
    val featured = state.catalogue.filter { it.id in featuredIds }
    val remaining = state.catalogue.filterNot { it.id in featuredIds }
    ContentList {
        item { Heading("Explore curated looks") }
        item { Text("${state.catalogue.size} exact offline-photo looks, ready to save or plan.", style = MaterialTheme.typography.bodyLarge) }
        if (state.catalogue.isEmpty()) {
            item { EmptyState("Loading photo catalogue", "The local photo catalogue is being prepared.") }
        } else {
            item { Text("Featured lookbook", style = MaterialTheme.typography.titleLarge, modifier = Modifier.semantics { heading() }) }
            items(featured, key = { it.id }) { item ->
                OutfitCard(item, viewModel.validation(item).approved, { viewModel.save(item) }, { viewModel.planNextMonday(item) })
            }
            item { Text("All offline photo looks", style = MaterialTheme.typography.titleLarge, modifier = Modifier.semantics { heading() }) }
            items(remaining, key = { it.id }) { item ->
                OutfitCard(item, viewModel.validation(item).approved, { viewModel.save(item) }, { viewModel.planNextMonday(item) })
            }
        }
    }
}

@Composable
private fun WardrobeScreen(state: MenStyleUiState, viewModel: MenStyleViewModel) {
    var name by remember { mutableStateOf("") }
    var colour by remember { mutableStateOf("") }
    var fabric by remember { mutableStateOf("") }
    var pattern by remember { mutableStateOf("") }
    var size by remember { mutableStateOf("") }
    var fit by remember { mutableStateOf("") }
    var brand by remember { mutableStateOf("") }
    var tailoring by remember { mutableStateOf("") }
    var category by remember { mutableStateOf(GarmentCategory.DRESS_SHIRT) }
    var availability by remember { mutableStateOf("CLEAN") }
    var condition by remember { mutableStateOf("GOOD") }
    var editingId by remember { mutableStateOf<String?>(null) }
    var search by remember { mutableStateOf("") }
    var selectedPickerUri by remember { mutableStateOf<android.net.Uri?>(null) }
    var capturedFile by remember { mutableStateOf<File?>(null) }
    var chest by remember { mutableStateOf("") }
    var waist by remember { mutableStateOf("") }
    var inseam by remember { mutableStateOf("") }
    var measureLabel by remember { mutableStateOf("My measurements") }
    val context = LocalContext.current
    val photoPicker = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { selectedPickerUri = it; if (it != null) capturedFile = null }
    val camera = rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { saved ->
        if (!saved) capturedFile?.delete()
        if (!saved) capturedFile = null
    }
    fun resetEditor() {
        name = ""; colour = ""; fabric = ""; pattern = ""; size = ""; fit = ""; brand = ""; tailoring = ""
        category = GarmentCategory.DRESS_SHIRT; availability = "CLEAN"; condition = "GOOD"; editingId = null
        selectedPickerUri = null; capturedFile = null
    }
    val draft = GarmentDraft(editingId, name, category, colour, fabric, pattern, size, fit, condition, availability, brand, tailoring)
    val duplicates = WardrobeDuplicateDetector.find(draft, state.garments)
    val filtered = state.garments.filter { it.name.contains(search, true) || it.primaryColor.contains(search, true) || it.category.contains(search, true) }

    ContentList {
        item { Heading("My Wardrobe") }
        item { Text("Build a wardrobe that is private, accurate and ready to style.", style = MaterialTheme.typography.bodyLarge) }
        state.wardrobeMessage?.let { message ->
            item { Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.secondaryContainer)) { Column(Modifier.padding(14.dp)) { Text(message); OutlinedButton(onClick = viewModel::clearWardrobeMessage) { Text("Dismiss") } } } }
        }
        if (state.lastDeletedGarmentId != null) item { OutlinedButton(onClick = viewModel::restoreLastDeleted) { Text("Restore last deleted garment") } }
        item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
            Text(if (editingId == null) "Add a garment" else "Edit garment", style = MaterialTheme.typography.titleLarge)
            OutlinedTextField(name, { name = it }, label = { Text("Garment name") }, modifier = Modifier.fillMaxWidth().testTag("garment-name"))
            OutlinedTextField(colour, { colour = it }, label = { Text("Colour (manual correction)") }, modifier = Modifier.fillMaxWidth().testTag("garment-colour"))
            ColourLabel(if (colour.isBlank()) "Stone" else colour, modifier = Modifier.testTag("selected-colour-swatch"))
            Text("Colour palette", style = MaterialTheme.typography.labelLarge)
            ColourPalette(selected = colour, onSelect = { colour = it }, modifier = Modifier.testTag("wardrobe-colour-palette"))
            Text("Category: " + category.name.replace('_', ' '))
            Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = { category = GarmentCategory.entries[(category.ordinal + GarmentCategory.entries.size - 1) % GarmentCategory.entries.size] }) { Text("Previous category") }
                OutlinedButton(onClick = { category = GarmentCategory.entries[(category.ordinal + 1) % GarmentCategory.entries.size] }) { Text("Next category") }
            }
            PhotoRequiredMarker(Modifier.fillMaxWidth().testTag("wardrobe-garment-preview"))
            OutlinedTextField(fabric, { fabric = it }, label = { Text("Fabric") }, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(pattern, { pattern = it }, label = { Text("Pattern") }, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(size, { size = it }, label = { Text("Size") }, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(fit, { fit = it }, label = { Text("Fit preference") }, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(brand, { brand = it }, label = { Text("Brand (optional)") }, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(tailoring, { tailoring = it }, label = { Text("Tailoring / alteration notes") }, modifier = Modifier.fillMaxWidth())
            Text("Availability: " + availability.replace('_', ' ') + " · Condition: " + condition.replace('_', ' '))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = { availability = nextAvailability(availability) }) { Text("Change availability") }
                OutlinedButton(onClick = { condition = nextCondition(condition) }) { Text("Change condition") }
            }
            Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = { photoPicker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) }) { Text("Choose photo") }
                OutlinedButton(onClick = {
                    val pending = com.menstyle.app.data.WardrobeMediaStore(context).createCameraDestination()
                    capturedFile = pending.file; selectedPickerUri = null; camera.launch(pending.uri)
                }) { Text("Take photo") }
            }
            if (selectedPickerUri != null || capturedFile != null) Text("Photo ready to save", style = MaterialTheme.typography.labelLarge)
            if (duplicates.isNotEmpty()) Text("Possible duplicate: " + duplicates.joinToString { it.explanation }, color = MaterialTheme.colorScheme.error)
            Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = { viewModel.saveGarment(draft, selectedPickerUri, capturedFile); resetEditor() }) { Text(if (editingId == null) "Save garment" else "Save changes") }
                if (editingId != null) OutlinedButton(onClick = ::resetEditor) { Text("Cancel edit") }
            }
        } } }
        item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Body measurements", style = MaterialTheme.typography.titleMedium)
            OutlinedTextField(measureLabel, { measureLabel = it }, label = { Text("Profile label") }, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(chest, { chest = it }, label = { Text("Chest cm") }, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(waist, { waist = it }, label = { Text("Waist cm") }, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(inseam, { inseam = it }, label = { Text("Inseam cm") }, modifier = Modifier.fillMaxWidth())
            Button(onClick = { viewModel.saveMeasurements(measureLabel, chest, waist, inseam) }) { Text("Save measurements") }
        } } }
        item { OutlinedTextField(search, { search = it }, label = { Text("Search wardrobe") }, modifier = Modifier.fillMaxWidth()) }
        if (filtered.isEmpty()) item { EmptyState("No personal garments yet", "Add your first item with its details and photo.") }
        else items(filtered, key = { it.id }) { garment ->
            Card(modifier = Modifier.testTag("garment-card-" + garment.name)) { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                if (garment.imagePath != null) PrivateGarmentImage(garment.imagePath) else PhotoRequiredMarker(Modifier.fillMaxWidth())
                Text(garment.name, style = MaterialTheme.typography.titleLarge)
                ColourLabel(garment.primaryColor)
                Text(garment.category.replace('_', ' ') + " · " + garment.primaryColor)
                Text(listOf(garment.fabric, garment.pattern, garment.sizeLabel, garment.fit).filterNotNull().filter { it.isNotBlank() }.joinToString(" · "))
                Text("Availability: " + garment.availability.replace('_', ' ') + " · " + garment.condition)
                if (garment.tailoringNotes.isNotBlank()) Text("Tailoring: " + garment.tailoringNotes)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedButton(onClick = {
                        editingId = garment.id; name = garment.name; colour = garment.primaryColor
                        category = GarmentCategory.valueOf(garment.category); fabric = garment.fabric; pattern = garment.pattern
                        size = garment.sizeLabel.orEmpty(); fit = garment.fit; brand = garment.brand.orEmpty(); tailoring = garment.tailoringNotes
                        availability = garment.availability; condition = garment.condition; selectedPickerUri = null; capturedFile = null
                    }) { Text("Edit") }
                    OutlinedButton(onClick = { viewModel.deleteGarment(garment.id) }, modifier = Modifier.testTag("delete-" + garment.name)) { Text("Delete") }
                }
            } }
        }
    }
}

@Composable
private fun PrivateGarmentImage(path: String) {
    val image = remember(path) { BitmapFactory.decodeFile(path)?.asImageBitmap() }
    if (image != null) Image(image, "Private garment photo", Modifier.fillMaxWidth().height(180.dp), contentScale = ContentScale.Crop)
    else PhotoRequiredMarker(Modifier.fillMaxWidth())
}

private fun nextAvailability(current: String): String {
    val values = listOf("CLEAN", "WORN", "LAUNDRY", "IRONING", "DRY_CLEANING", "REPAIR", "SEASONAL_STORAGE", "DONATED", "UNAVAILABLE")
    return values[(values.indexOf(current).coerceAtLeast(0) + 1) % values.size]
}
private fun nextCondition(current: String): String {
    val values = listOf("NEW", "GOOD", "WORN", "NEEDS_REPAIR")
    return values[(values.indexOf(current).coerceAtLeast(0) + 1) % values.size]
}

@Composable
private fun StyleMeScreen(state: MenStyleUiState, viewModel: MenStyleViewModel) {
    val request = state.generationRequest
    var lookIndex by remember(state.generatedLooks.map { it.stableKey }) { mutableIntStateOf(0) }
    val current = state.generatedLooks.getOrNull(lookIndex.coerceIn(0, (state.generatedLooks.size - 1).coerceAtLeast(0)))
    val occasions = listOf(GenerationRequest.ANY_OCCASION, "Office", "Client meeting", "Casual Friday", "Wedding", "Church", "Traditional")
    val context = LocalContext.current
    ContentList {
        item { Heading("Style Me Generator") }
    item { Text("Rule-checked recommendations for the way you dress.", style = MaterialTheme.typography.bodyLarge) }
        item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Text("Generate a complete look", style = MaterialTheme.typography.titleMedium)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                FilterChip(selected = request.source == GenerationSource.CATALOGUE, onClick = { viewModel.generate(GenerationSource.CATALOGUE, request.occasion) }, label = { Text("Catalogue inspiration") })
                FilterChip(selected = request.source == GenerationSource.OWNED_WARDROBE, onClick = { viewModel.generate(GenerationSource.OWNED_WARDROBE, request.occasion) }, label = { Text("Only my wardrobe") })
            }
            Text("Occasion")
            Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                occasions.forEach { occasion -> FilterChip(selected = request.occasion == occasion, onClick = { viewModel.generate(request.source, occasion, request.lockedGarmentId) }, label = { Text(occasion) }) }
            }
            request.weatherCondition?.let { condition -> Text("Weather filter: ${condition.lowercase()}${request.temperatureC?.let { " at $it°C" } ?: ""}", style = MaterialTheme.typography.bodySmall) }
            Button(onClick = { viewModel.generate(request.source, request.occasion, request.lockedGarmentId) }, modifier = Modifier.testTag("generate-outfits")) { Text("Generate approved outfits") }
        } } }
        if (request.source == GenerationSource.OWNED_WARDROBE) item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Style around a clean owned garment", style = MaterialTheme.typography.titleMedium)
            val clean = state.garments.filter { it.availability == "CLEAN" && it.condition != "NEEDS_REPAIR" }
            if (clean.isEmpty()) Text("Add clean shirts, trousers, footwear and a belt to generate wardrobe-only looks.")
            else Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                clean.forEach { garment ->
                    FilterChip(selected = request.lockedGarmentId == garment.id, onClick = {
                        viewModel.generate(GenerationSource.OWNED_WARDROBE, request.occasion, if (request.lockedGarmentId == garment.id) null else garment.id)
                    }, label = { Text("Lock ${garment.name}") })
                }
            }
        } } }
        state.generatorMessage?.let { item { OfflineStatus(it) } }
        if (current == null) item { EmptyState("No valid complete outfit", if (request.source == GenerationSource.OWNED_WARDROBE) "Add clean compatible top, lower garment, footwear and matching belt; unavailable items are excluded." else "Choose another occasion or switch styling mode in Settings.") }
        else {
            item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text("Selected approved combination", style = MaterialTheme.typography.titleLarge)
                GeneratedOutfitPreview(current, state, Modifier.fillMaxWidth().height(320.dp).testTag("mix-match-preview"))
                Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(12.dp)) { ColourLabel(current.definition.secondaryColor); ColourLabel(current.definition.primaryColor); ColourLabel(current.definition.trousers); ColourLabel(current.definition.shoes) }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedButton(onClick = { lookIndex = (lookIndex + state.generatedLooks.size - 1) % state.generatedLooks.size }) { Text("Previous") }
                    OutlinedButton(onClick = { lookIndex = (lookIndex + 1) % state.generatedLooks.size }, modifier = Modifier.testTag("next-photographed-look")) { Text("Next") }
                }
            } } }
            item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text(current.definition.name, style = MaterialTheme.typography.titleMedium)
                Text("Approved score: ${current.score}/100", modifier = Modifier.testTag("generated-score"))
                Text("Top: ${current.definition.shirt}")
                Text("Trousers: ${current.definition.trousers}")
                Text("Footwear: ${current.definition.shoes} · ${current.definition.belt}")
                Text(current.reasons.firstOrNull() ?: "Approved")
                Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = { viewModel.saveGenerated(current) }) { Text("Save") }
                    OutlinedButton(onClick = { viewModel.saveGenerated(current, favorite = true) }) { Text("Save favourite") }
                    OutlinedButton(onClick = { viewModel.shareGenerated(context, current) }) { Text("Export & share PNG") }
                    OutlinedButton(onClick = { viewModel.rescue(current) }) { Text("Rescue") }
                }
            } } }
            if (state.generatedLooks.size >= 2) item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("Compare approved alternatives", style = MaterialTheme.typography.titleMedium)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    state.generatedLooks.take(2).forEach { candidate ->
                        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                            GeneratedOutfitPreview(candidate, state, Modifier.fillMaxWidth().height(145.dp))
                            Text(candidate.definition.name, style = MaterialTheme.typography.labelLarge)
                            Text("${candidate.score}/100 · ${candidate.definition.occasion}", style = MaterialTheme.typography.bodySmall)
                        }
                    }
                }
            } } }
        }
        if (state.generatedSaved.isNotEmpty()) item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Saved generated outfits", style = MaterialTheme.typography.titleMedium)
            state.generatedSaved.take(5).forEach { saved ->
                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text(saved.name, style = MaterialTheme.typography.bodyLarge)
                    Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        OutlinedButton(onClick = { viewModel.editGenerated(saved) }) { Text("Edit") }
                        OutlinedButton(onClick = { viewModel.duplicateGenerated(saved) }) { Text("Duplicate") }
                        OutlinedButton(onClick = { viewModel.toggleGeneratedFavorite(saved.id, saved.id in state.generatedFavorites) }) { Text(if (saved.id in state.generatedFavorites) "Unfavourite" else "Favourite") }
                    }
                }
            }
        } } }
    }
}

@Composable
private fun GeneratedOutfitPreview(outfit: GeneratedOutfit, state: MenStyleUiState, modifier: Modifier = Modifier) {
    val catalogueItem = outfit.catalogueOutfitId?.let { id -> state.catalogue.firstOrNull { it.id == id } }
    if (catalogueItem != null) OutfitPreview(catalogueItem, modifier, testTag = "generated-catalogue-preview")
    else {
        val selected = outfit.garmentIdsBySlot.values.mapNotNull { id -> state.garments.firstOrNull { it.id == id } }
        Column(modifier = modifier, verticalArrangement = Arrangement.spacedBy(6.dp)) {
            selected.forEach { garment ->
                if (garment.imagePath != null) PrivateGarmentImage(garment.imagePath)
                else PhotoRequiredMarker(Modifier.fillMaxWidth())
                Text("${garment.name} · ${garment.primaryColor}")
            }
        }
    }
}

@Composable
private fun PlannerScreen(state: MenStyleUiState, viewModel: MenStyleViewModel) {
    var dateText by remember { mutableStateOf(LocalDate.now().toString()) }
    var savedIndex by remember(state.saved.map { it.id }) { mutableIntStateOf(0) }
    var eveningMinute by remember(state.reminderSettings.updatedAt) { mutableStateOf(state.reminderSettings.eveningMinuteOfDay.toString()) }
    var morningMinute by remember(state.reminderSettings.updatedAt) { mutableStateOf(state.reminderSettings.morningMinuteOfDay.toString()) }
    var weekdays by remember(state.reminderSettings.updatedAt) { mutableStateOf(state.reminderSettings.weekdaysCsv) }
    var eveningEnabled by remember(state.reminderSettings.updatedAt) { mutableStateOf(state.reminderSettings.eveningEnabled) }
    var morningEnabled by remember(state.reminderSettings.updatedAt) { mutableStateOf(state.reminderSettings.morningEnabled) }
    val selected = state.saved.getOrNull(savedIndex.coerceIn(0, (state.saved.size - 1).coerceAtLeast(0)))
    ContentList {
        item { Heading("Weekly Planner") }
        item { Text("Plan your week, prepare each look and keep your rotation fresh.", style = MaterialTheme.typography.bodyLarge) }
        state.plannerMessage?.let { item { OfflineStatus(it) } }
        item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Assign a saved outfit", style = MaterialTheme.typography.titleMedium)
            OutlinedTextField(dateText, { dateText = it }, label = { Text("Date (YYYY-MM-DD)") }, modifier = Modifier.fillMaxWidth().testTag("planner-date"))
            if (selected == null) Text("Save an approved catalogue look first, then return here to assign it.")
            else {
                Text("Selected: ${scheduledName(state, selected.id)}")
                Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedButton(onClick = { savedIndex = (savedIndex + state.saved.size - 1) % state.saved.size }) { Text("Previous saved") }
                    OutlinedButton(onClick = { savedIndex = (savedIndex + 1) % state.saved.size }) { Text("Next saved") }
                    Button(onClick = { viewModel.assignPlan(dateText, selected.id) }, modifier = Modifier.testTag("assign-plan")) { Text("Assign date") }
                }
            }
            Button(onClick = { viewModel.autoPlanWeekDate(dateText) }, modifier = Modifier.testTag("auto-plan-week")) { Text("Auto-plan 7 days") }
        } } }
        item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Local reminders", style = MaterialTheme.typography.titleMedium)
            Text("Choose when you want to prepare and wear your planned looks.", style = MaterialTheme.typography.bodySmall)
            Row(verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) { Checkbox(eveningEnabled, { eveningEnabled = it }); Text("Evening preparation reminder") }
            OutlinedTextField(eveningMinute, { eveningMinute = it }, label = { Text("Evening minute of day (e.g. 1140 = 19:00)") }, modifier = Modifier.fillMaxWidth())
            Row(verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) { Checkbox(morningEnabled, { morningEnabled = it }); Text("Morning outfit reminder") }
            OutlinedTextField(morningMinute, { morningMinute = it }, label = { Text("Morning minute of day (e.g. 420 = 07:00)") }, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(weekdays, { weekdays = it }, label = { Text("Weekdays 1=Mon … 7=Sun") }, modifier = Modifier.fillMaxWidth())
            Button(onClick = { viewModel.saveReminderSettings(eveningEnabled, eveningMinute.toIntOrNull() ?: -1, morningEnabled, morningMinute.toIntOrNull() ?: -1, weekdays) }) { Text("Save reminder settings") }
        } } }
        if (state.scheduled.isEmpty()) item { EmptyState("No planned outfits", "Assign a saved look to a date or create a balanced seven-day plan. It remains on this device without internet.") }
        else items(state.scheduled, key = { it.dateIso }) { scheduled ->
            val checklist = state.checklistItems.filter { it.scheduledDateIso == scheduled.dateIso }
            Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                ScheduleCard(scheduled.dateIso, scheduledName(state, scheduled.savedOutfitId), scheduledOutfit(state, scheduled.savedOutfitId))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (selected != null) OutlinedButton(onClick = { viewModel.assignPlan(scheduled.dateIso, selected.id) }) { Text("Replace") }
                    OutlinedButton(onClick = { viewModel.removePlan(scheduled.dateIso) }) { Text("Remove") }
                }
                if (checklist.isNotEmpty()) {
                    Text("Preparation checklist", style = MaterialTheme.typography.titleSmall)
                    checklist.forEach { item -> Row(verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
                        Checkbox(item.checked, { checked -> viewModel.setChecklistChecked(item, checked) })
                        Text(item.label)
                    } }
                }
            } }
        }
    }
}

@Composable
private fun SettingsScreen(state: MenStyleUiState, viewModel: MenStyleViewModel, onScheduleReminder: () -> Unit, onCareAnalytics: () -> Unit, onWeatherTravel: () -> Unit, onGuides: () -> Unit, onBackupPrivacy: () -> Unit, onPhotoAssessment: () -> Unit) {
    var favouriteColours by remember(state.stylePreferences.updatedAt) { mutableStateOf(state.stylePreferences.favoriteColors) }
    var avoidedColours by remember(state.stylePreferences.updatedAt) { mutableStateOf(state.stylePreferences.avoidedColors) }
    var preferredFits by remember(state.stylePreferences.updatedAt) { mutableStateOf(state.stylePreferences.preferredFits) }
    var workplaceRules by remember(state.stylePreferences.updatedAt) { mutableStateOf(state.stylePreferences.workplaceRules) }
    ContentList {
    item { Heading("Preferences & reminders") }
    item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Text("Dress-code mode", style = MaterialTheme.typography.titleMedium)
        Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) { FilterChip(selected = state.strictOffice, onClick = { viewModel.setStrictOffice(true) }, label = { Text("Professional") }); FilterChip(selected = !state.strictOffice, onClick = { viewModel.setStrictOffice(false) }, label = { Text("Smart Creative") }) }
        Text("Jeans are excluded while Professional mode is active.")
    } } }
    item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Text("Notification permission", style = MaterialTheme.typography.titleMedium)
        Button(onClick = onScheduleReminder, modifier = Modifier.semantics { contentDescription = "Request local notification permission" }) { Text("Allow outfit notifications") }
        Text("Set your reminder times and days in Weekly Planner.", style = MaterialTheme.typography.bodySmall)
    } } }
    item { OutlinedButton(onClick = onBackupPrivacy, modifier = Modifier.testTag("open-backup-privacy")) { Text("Backup & privacy") } }
    item { OutlinedButton(onClick = onPhotoAssessment, modifier = Modifier.testTag("open-photo-assessment")) { Text("Assess a clothing photo") } }
    item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text("Care, analytics & shopping", style = MaterialTheme.typography.titleMedium)
        Text("Track real wear, care queues, budgets and locally calculated essentials.")
        Button(onClick = onCareAnalytics, modifier = Modifier.testTag("open-care-analytics")) { Text("Open care & analytics") }
    } } }
    item { OutlinedButton(onClick = onWeatherTravel, modifier = Modifier.testTag("open-weather-travel")) { Text("Weather, events & travel") } }
    item { OutlinedButton(onClick = onGuides, modifier = Modifier.testTag("open-guides")) { Text("Dressing guides") } }
    item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text("Local personalization & privacy", style = MaterialTheme.typography.titleMedium)
        Text("These preferences tailor ranking without changing dress-code rules.", style = MaterialTheme.typography.bodySmall)
        OutlinedTextField(favouriteColours, { favouriteColours = it }, label = { Text("Favourite colours") }, modifier = Modifier.fillMaxWidth())
        OutlinedTextField(avoidedColours, { avoidedColours = it }, label = { Text("Avoided colours") }, modifier = Modifier.fillMaxWidth())
        OutlinedTextField(preferredFits, { preferredFits = it }, label = { Text("Preferred fits") }, modifier = Modifier.fillMaxWidth())
        OutlinedTextField(workplaceRules, { workplaceRules = it }, label = { Text("Personal workplace dress code") }, modifier = Modifier.fillMaxWidth())
        Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) { Button(onClick = { viewModel.saveStylePreferences(favouriteColours, avoidedColours, preferredFits, workplaceRules) }) { Text("Save preferences") }; OutlinedButton(onClick = { viewModel.resetStylePreferences() }) { Text("Reset local preferences") } }
    } } }
}
}

@Composable
private fun BackupPrivacyScreen(state: MenStyleUiState, viewModel: MenStyleViewModel) {
    var exportPassphrase by remember { mutableStateOf("") }
    var confirmPassphrase by remember { mutableStateOf("") }
    var restorePassphrase by remember { mutableStateOf("") }
    var deleteArmed by remember { mutableStateOf(false) }
    val createDocument = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/octet-stream")) { uri ->
        if (uri != null) {
            val passphrase = exportPassphrase.toCharArray()
            exportPassphrase = ""; confirmPassphrase = ""
            viewModel.exportPortableBackup(uri, passphrase)
        }
    }
    val openDocument = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            val passphrase = restorePassphrase.toCharArray()
            restorePassphrase = ""
            viewModel.stagePortableRestore(uri, passphrase)
        }
    }
    ContentList {
        item { Heading("Backup & privacy") }
        state.backupMessage?.let { item { OfflineStatus(it) } }
        item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Text("Encrypted export", style = MaterialTheme.typography.titleMedium)
            Text("Choose a passphrase you can remember. It is never stored by MenStyle.", style = MaterialTheme.typography.bodySmall)
            OutlinedTextField(exportPassphrase, { exportPassphrase = it }, label = { Text("Backup passphrase") }, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(confirmPassphrase, { confirmPassphrase = it }, label = { Text("Confirm passphrase") }, modifier = Modifier.fillMaxWidth())
            Button(
                enabled = exportPassphrase.length >= 12 && exportPassphrase == confirmPassphrase,
                onClick = { createDocument.launch("menstyle-backup.msb") },
                modifier = Modifier.testTag("export-encrypted-backup")
            ) { Text("Export encrypted backup") }
        } } }
        item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Text("Restore encrypted backup", style = MaterialTheme.typography.titleMedium)
            Text("MenStyle verifies the archive before changing any data. A restore replaces local wardrobe records and photographs.", style = MaterialTheme.typography.bodySmall)
            OutlinedTextField(restorePassphrase, { restorePassphrase = it }, label = { Text("Backup passphrase") }, modifier = Modifier.fillMaxWidth())
            OutlinedButton(enabled = restorePassphrase.length >= 12, onClick = { openDocument.launch(arrayOf("application/octet-stream", "application/*")) }, modifier = Modifier.testTag("import-encrypted-backup")) { Text("Choose backup file") }
            if (state.pendingRestore) {
                Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = viewModel::applyPendingRestore, modifier = Modifier.testTag("apply-verified-restore")) { Text("Apply & restart") }
                    OutlinedButton(onClick = viewModel::discardPendingRestore) { Text("Discard") }
                }
            }
        } } }
        item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text("Cloud sync", style = MaterialTheme.typography.titleMedium)
            Text("Cloud sync is optional and unavailable until the app owner configures a provider. No account, photograph or wardrobe record is sent from this build.", style = MaterialTheme.typography.bodySmall)
        } } }
        item { Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.errorContainer)) { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Delete local data", style = MaterialTheme.typography.titleMedium)
            Text("This permanently removes MenStyle records, private photographs and local encrypted archives from this device.", style = MaterialTheme.typography.bodySmall)
            if (deleteArmed) {
                Button(onClick = viewModel::eraseAllLocalData, modifier = Modifier.testTag("confirm-delete-local-data")) { Text("Confirm permanent deletion") }
            } else {
                OutlinedButton(onClick = { deleteArmed = true }, modifier = Modifier.testTag("delete-local-data")) { Text("Delete local data") }
            }
        } } }
    }
}

@Composable
private fun PhotoAssessmentScreen(state: MenStyleUiState, viewModel: MenStyleViewModel) {
    val context = LocalContext.current
    var preview by remember { mutableStateOf<Bitmap?>(null) }
    val gallery = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        if (uri != null) {
            preview = decodeAssessmentPreview(context, uri)
            viewModel.analysePhoto(uri)
        }
    }
    val camera = rememberLauncherForActivityResult(ActivityResultContracts.TakePicturePreview()) { bitmap ->
        if (bitmap != null) { preview = bitmap; viewModel.analysePhoto(bitmap) }
    }
    ContentList {
        item { Heading("Photo outfit assessment") }
        item { Text("Assess the visible colours in a clothing or outfit photo. This local tool cannot reliably identify fit, fabric, occasion, hidden layers or garment category.", style = MaterialTheme.typography.bodyLarge) }
        item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Text("Choose a photo", style = MaterialTheme.typography.titleMedium)
            Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = { gallery.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) }, modifier = Modifier.testTag("analyse-photo-picker")) { Text("Choose photo") }
                OutlinedButton(onClick = { camera.launch(null) }, modifier = Modifier.testTag("analyse-camera-preview")) { Text("Use camera") }
            }
            Text("Processing happens on this device. MenStyle does not upload or retain this assessment image.", style = MaterialTheme.typography.bodySmall)
            preview?.let { Image(it.asImageBitmap(), "Selected clothing photo for local assessment", Modifier.fillMaxWidth().height(220.dp), contentScale = ContentScale.Crop) }
        } } }
        state.visionMessage?.let { item { OfflineStatus(it) } }
        state.photoAnalysis?.let { analysis ->
            item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("Visible-colour result", style = MaterialTheme.typography.titleMedium)
                if (analysis.colourName != null) {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        ColourSwatch(analysis.colourName, size = 28.dp)
                        Text("${analysis.colourName} ${analysis.colourHex ?: ""}", style = MaterialTheme.typography.titleSmall)
                    }
                    Text("Dominant-colour confidence: ${analysis.confidencePercent}% from ${analysis.foregroundCoveragePercent}% non-background pixels.")
                    if (analysis.backgroundSimplified) Text("Near-white plain background pixels were excluded for this colour calculation.", style = MaterialTheme.typography.bodySmall)
                } else Text("No reliable dominant garment colour was found.")
                Text(analysis.categoryStatus, style = MaterialTheme.typography.bodySmall)
            } } }
            item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("Complete the assessment manually", style = MaterialTheme.typography.titleMedium)
                Text("Use My Wardrobe to choose the garment category, correct the colour, and add fabric, pattern, fit and occasion. Once those fields are confirmed, the offline styling engine can validate a complete outfit against its real rules.")
                OutlinedButton(onClick = viewModel::clearPhotoAnalysis) { Text("Clear photo assessment") }
            } } }
        }
        item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text("Optional cloud assessment", style = MaterialTheme.typography.titleMedium)
            Text("No cloud vision provider is configured in this build, and no photograph is transmitted. A future provider must ask for explicit upload consent before any request; local manual correction remains available.", style = MaterialTheme.typography.bodySmall)
        } } }
    }
}

private fun decodeAssessmentPreview(context: android.content.Context, uri: android.net.Uri): Bitmap? = runCatching {
    val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
    context.contentResolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it, null, bounds) }
    var sample = 1
    while (bounds.outWidth / sample > 720 || bounds.outHeight / sample > 720) sample *= 2
    context.contentResolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it, null, BitmapFactory.Options().apply { inSampleSize = sample }) }
}.getOrNull()

@Composable private fun GuidesScreen() = ContentList {
    item { Heading("Men's dressing guides") }
    item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) { Text("Necktie & bow tie", style=MaterialTheme.typography.titleMedium); TieTutorialVisual(Modifier.fillMaxWidth().height(120.dp)); Text("1. Cross the wide blade. 2. Bring it up through the collar. 3. Pass it through the front loop. 4. Tighten to a centred dimple at belt line. Bow ties should be symmetrical and secure.") } } }
    item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) { Text("Suits, shirts & footwear", style=MaterialTheme.typography.titleMedium); GarmentVisual("DRESS_SHIRT", "Pale blue", Modifier.fillMaxWidth().height(115.dp)); Text("Button the top button of a two-button jacket when standing; unbutton when seated. Shirt collar should admit one finger. Match leather belt formality and colour to dress shoes.") } } }
    item { Card { Column(Modifier.padding(16.dp)) { Text("Accessories, fabric & grooming", style=MaterialTheme.typography.titleMedium); Text("Coordinate a pocket square without exactly copying the tie. Limit competing patterns, balance texture, keep shoes clean, and use grooming/fragrance lightly for the occasion.") } } }
}

@Composable private fun WeatherTravelScreen(state: MenStyleUiState, viewModel: MenStyleViewModel) {
    var destination by remember { mutableStateOf("") }; var temperature by remember { mutableStateOf("") }; var condition by remember { mutableStateOf("MILD") }
    var eventTitle by remember { mutableStateOf("") }; var eventType by remember { mutableStateOf("CORPORATE_MEETING") }
    var tripName by remember { mutableStateOf("") }; var days by remember { mutableStateOf("3") }
    ContentList {
        item { Heading("Weather, events & travel") }; item { Text("Set the conditions, occasion and trip details for every plan.", style = MaterialTheme.typography.bodyLarge) }
        state.travelMessage?.let { item { OfflineStatus(it) } }
        item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) { Text("Manual weather", style = MaterialTheme.typography.titleMedium); OutlinedTextField(destination, { destination=it }, label={Text("Destination")}, modifier=Modifier.fillMaxWidth()); OutlinedTextField(temperature,{temperature=it},label={Text("Temperature °C (optional)")}, modifier=Modifier.fillMaxWidth()); Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) { listOf("HOT","MILD","COOL","RAIN").forEach { FilterChip(condition==it,{condition=it},{Text(it)}) } }; Button(onClick={viewModel.saveManualWeather(destination,temperature,condition)}){Text("Save manual weather")}; state.weatherSnapshots.firstOrNull()?.let { Text("Latest: ${it.locationLabel} · ${it.condition} · ${it.temperatureC ?: "temperature not entered"}") } } } }
        item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) { Text("Occasion and dress code", style=MaterialTheme.typography.titleMedium); OutlinedTextField(eventTitle,{eventTitle=it},label={Text("Event title")},modifier=Modifier.fillMaxWidth()); OutlinedTextField(eventType,{eventType=it},label={Text("Type: CORPORATE_MEETING, CHURCH, WEDDING…")},modifier=Modifier.fillMaxWidth()); Button(onClick={viewModel.saveEvent(eventTitle,eventType)}){Text("Save local event")}; state.events.take(3).forEach { Text("${it.title} · ${it.dressCodeOverride ?: "SMART_CASUAL"}") } } } }
        item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) { Text("Travel packing", style=MaterialTheme.typography.titleMedium); OutlinedTextField(tripName,{tripName=it},label={Text("Trip / conference name")},modifier=Modifier.fillMaxWidth()); OutlinedTextField(days,{days=it},label={Text("Days")},modifier=Modifier.fillMaxWidth()); Button(onClick={viewModel.createTrip(tripName,destination,days,condition)}){Text("Create coordinated packing list")}; state.trips.take(3).forEach { Text("${it.name} · ${it.destination} · ${it.notes}") } } } }
    }
}

@Composable
private fun CareAnalyticsScreen(state: MenStyleUiState, viewModel: MenStyleViewModel) {
    var selectedIndex by remember(state.garments.map { it.id }) { mutableIntStateOf(0) }
    var careNotes by remember { mutableStateOf("") }
    var alteration by remember { mutableStateOf("Hem / alteration") }
    var wishName by remember { mutableStateOf("") }
    var wishCategory by remember { mutableStateOf("ACCESSORY") }
    var wishPrice by remember { mutableStateOf("") }
    var budgetName by remember { mutableStateOf("Wardrobe budget") }
    var budgetNaira by remember { mutableStateOf("") }
    var feedbackIndex by remember(state.generatedSaved.map { it.id }) { mutableIntStateOf(0) }
    var comfort by remember { mutableStateOf("4") }; var fitRating by remember { mutableStateOf("4") }
    var confidence by remember { mutableStateOf("4") }; var satisfaction by remember { mutableStateOf("4") }
    var feedbackNote by remember { mutableStateOf("") }
    val selected = state.garments.getOrNull(selectedIndex.coerceIn(0, (state.garments.size - 1).coerceAtLeast(0)))
    val insights = WardrobeAnalytics.insights(state.garments, state.garmentWear)
    val capsule = WardrobeAnalytics.capsule(state.garments)
    val essentials = WardrobeAnalytics.essentials(state.garments)
    val budgets = WardrobeAnalytics.budgets(state.budgets, state.shoppingWishes)
    ContentList {
        item { Heading("Care, analytics & shopping") }
        item { Text("Track care, rotation and shopping from your wardrobe.", style = MaterialTheme.typography.bodyLarge) }
        state.careMessage?.let { item { OfflineStatus(it) } }
        item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Care queue", style = MaterialTheme.typography.titleMedium)
            if (selected == null) Text("Add a wardrobe garment before tracking care.") else {
                Text("Selected: ${selected.name} · ${selected.availability.replace('_', ' ')}")
                Text(FabricCareGuidance.forFabric(selected.fabric), style = MaterialTheme.typography.bodySmall)
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    OutlinedButton(onClick = { selectedIndex = (selectedIndex + state.garments.size - 1) % state.garments.size }) { Text("Previous") }
                    OutlinedButton(onClick = { selectedIndex = (selectedIndex + 1) % state.garments.size }) { Text("Next") }
                }
                OutlinedTextField(careNotes, { careNotes = it }, label = { Text("Care notes / due detail") }, modifier = Modifier.fillMaxWidth())
                Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    Button(onClick = { viewModel.addCare(selected.id, "LAUNDRY", careNotes) }) { Text("Laundry") }
                    Button(onClick = { viewModel.addCare(selected.id, "IRONING", careNotes) }) { Text("Iron") }
                    Button(onClick = { viewModel.addCare(selected.id, "DRY_CLEANING", careNotes) }) { Text("Dry clean") }
                    Button(onClick = { viewModel.addCare(selected.id, "REPAIR", careNotes) }) { Text("Repair") }
                }
                Button(onClick = { viewModel.recordWear(selected.id) }, modifier = Modifier.testTag("record-wear")) { Text("Record wear today") }
                OutlinedTextField(alteration, { alteration = it }, label = { Text("Tailoring / alteration") }, modifier = Modifier.fillMaxWidth())
                OutlinedButton(onClick = { viewModel.addTailoring(selected.id, alteration, careNotes) }) { Text("Save tailoring record") }
            }
            state.careTasks.filter { it.status == "OPEN" }.forEach { task ->
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) { Text("${task.taskType.replace('_', ' ')} · ${state.garments.firstOrNull { it.id == task.garmentId }?.name ?: "Deleted garment"}"); OutlinedButton(onClick = { viewModel.completeCare(task.id) }) { Text("Complete") } }
            }
        } } }
        item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
            Text("Wear and value", style = MaterialTheme.typography.titleMedium)
            if (insights.isEmpty()) Text("No personal garments yet.") else insights.forEach { insight ->
                val cost = insight.costPerWearMinor?.let { "₦${it / 100}" } ?: if (insight.garment.purchaseCostMinor == null) "Price not entered" else "No wear recorded"
                Text("${insight.garment.name}: ${insight.wears} real wears · $cost per wear · ${insight.rotationLabel}")
            }
        } } }
        item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Post-wear feedback", style = MaterialTheme.typography.titleMedium)
            val ratedOutfit = state.generatedSaved.getOrNull(feedbackIndex.coerceIn(0, (state.generatedSaved.size - 1).coerceAtLeast(0)))
            if (ratedOutfit == null) Text("Save a generated outfit before recording feedback.") else {
                Text(ratedOutfit.name)
                Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedButton(onClick = { feedbackIndex = (feedbackIndex + state.generatedSaved.size - 1) % state.generatedSaved.size }) { Text("Previous") }
                    OutlinedButton(onClick = { feedbackIndex = (feedbackIndex + 1) % state.generatedSaved.size }) { Text("Next") }
                }
                OutlinedTextField(comfort, { comfort = it }, label = { Text("Comfort (1–5)") }, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(fitRating, { fitRating = it }, label = { Text("Fit (1–5)") }, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(confidence, { confidence = it }, label = { Text("Confidence (1–5)") }, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(satisfaction, { satisfaction = it }, label = { Text("Satisfaction (1–5)") }, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(feedbackNote, { feedbackNote = it }, label = { Text("Private note (optional)") }, modifier = Modifier.fillMaxWidth())
                Button(onClick = { viewModel.recordOutfitFeedback(ratedOutfit.id, comfort.toIntOrNull() ?: 0, fitRating.toIntOrNull() ?: 0, confidence.toIntOrNull() ?: 0, satisfaction.toIntOrNull() ?: 0, feedbackNote) }) { Text("Save feedback") }
            }
        } } }
        item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
            Text("Available capsule", style = MaterialTheme.typography.titleMedium)
            Text(if (capsule.isEmpty()) "Add clean garments to build a capsule." else capsule.joinToString { it.name })
            Text("Only clean items ready to wear are included.", style = MaterialTheme.typography.bodySmall)
        } } }
        item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
            Text("Missing essentials", style = MaterialTheme.typography.titleMedium)
            if (essentials.isEmpty()) Text("Your available wardrobe covers the local essentials rules.")
            essentials.forEach { essential ->
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) { Text("${essential.name} · enables up to ${essential.combinationsEnabled} local combinations"); OutlinedButton(onClick = { viewModel.saveWish(essential.name, essential.category, "") }) { Text("Add") } }
            }
        } } }
        item { Card { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
            Text("Shopping & budgets", style = MaterialTheme.typography.titleMedium)
            OutlinedTextField(wishName, { wishName = it }, label = { Text("Wish name") }, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(wishCategory, { wishCategory = it }, label = { Text("Category") }, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(wishPrice, { wishPrice = it }, label = { Text("Your target price (NGN, optional)") }, modifier = Modifier.fillMaxWidth())
            Button(onClick = { viewModel.saveWish(wishName, wishCategory, wishPrice) }) { Text("Add shopping wish") }
            OutlinedTextField(budgetName, { budgetName = it }, label = { Text("Budget name") }, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(budgetNaira, { budgetNaira = it }, label = { Text("Budget limit (NGN)") }, modifier = Modifier.fillMaxWidth())
            Button(onClick = { viewModel.saveBudget(budgetName, budgetNaira) }) { Text("Save budget") }
            budgets.forEach { budget -> Text("${budget.budget.name}: ₦${budget.remainingMinor / 100} remaining after ₦${budget.committedMinor / 100} of entered wish estimates") }
            state.shoppingWishes.filter { it.status == "OPEN" }.forEach { wish -> Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) { Text("${wish.name} · ${wish.targetPriceMinor?.let { "₦${it / 100}" } ?: "No price entered"}"); OutlinedButton(onClick = { viewModel.markWishPurchased(wish) }) { Text("Purchased") } } }
        } } }
    }
}

private fun scheduledName(state: MenStyleUiState, savedId: String): String {
    val catalogueId = state.saved.firstOrNull { it.id == savedId }?.catalogueId
    return state.catalogue.firstOrNull { it.id == catalogueId }?.name ?: "Saved look unavailable"
}

private fun scheduledOutfit(state: MenStyleUiState, savedId: String): CatalogueOutfitEntity? {
    val catalogueId = state.saved.firstOrNull { it.id == savedId }?.catalogueId
    return state.catalogue.firstOrNull { it.id == catalogueId }
}

@Composable private fun Heading(text: String) = Text(text, style = MaterialTheme.typography.headlineMedium, modifier = Modifier.semantics { heading() })
@Composable private fun OfflineStatus(text: String) = Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.secondaryContainer)) { Text(text, modifier = Modifier.padding(14.dp), color = MaterialTheme.colorScheme.onSecondaryContainer) }
@Composable private fun EmptyState(title: String, body: String) = Card { Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) { Text(title, style = MaterialTheme.typography.titleMedium); Text(body) } }
@Composable
private fun PhotoRequiredMarker(modifier: Modifier = Modifier) = Card(modifier = modifier) {
    Box(
        modifier = Modifier.fillMaxWidth().height(128.dp).padding(16.dp),
        contentAlignment = Alignment.Center
    ) {
        Text("Add garment photo", style = MaterialTheme.typography.titleSmall)
    }
}
@Composable
private fun ScheduleCard(date: String, name: String, outfit: CatalogueOutfitEntity?) = Card {
    Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text(date, style = MaterialTheme.typography.labelLarge)
        if (outfit != null) OutfitPreview(outfit, Modifier.fillMaxWidth().height(165.dp), compact = true, testTag = "planned-preview-$date")
        Text(name, style = MaterialTheme.typography.titleMedium)
    }
}

@Composable
private fun OutfitCard(item: CatalogueOutfitEntity, approved: Boolean, onSave: () -> Unit, onPlan: () -> Unit) {
    Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant)) { Column(modifier = Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
        Text(item.name, style = MaterialTheme.typography.titleLarge); Text(item.occasion, style = MaterialTheme.typography.labelLarge)
        OutfitPreview(item, Modifier.fillMaxWidth().height(260.dp), testTag = "catalogue-outfit-board")
        Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(12.dp)) { ColourLabel(item.secondaryColor); ColourLabel(item.primaryColor); ColourLabel(item.trousers); ColourLabel(item.shoes) }
        Text("${item.shirt} · ${item.trousers}"); Text("${item.shoes} · ${item.belt}"); item.tie?.let { Text(it) }
        Text(
            if (approved) "Approved for ${item.occasion}" else "Not available in your selected dress-code mode.",
            color = if (approved) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.error
        )
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) { Button(enabled = approved, onClick = onSave) { Text("Save look") }; OutlinedButton(enabled = approved, onClick = onPlan) { Text("Plan Monday") } }
    } }
}

private val wardrobeColourOptions = listOf("White", "Pale blue", "Navy", "Charcoal", "Black", "Grey", "Stone", "Camel", "Olive", "Forest green", "Burgundy", "Dark indigo", "Brown")

private fun nextPaletteColour(current: String): String {
    val currentIndex = wardrobeColourOptions.indexOfFirst { it.equals(current, true) }
    return wardrobeColourOptions[(currentIndex.coerceAtLeast(0) + 1) % wardrobeColourOptions.size]
}

@Composable
private fun ColourPalette(selected: String, onSelect: (String) -> Unit, modifier: Modifier = Modifier, tagPrefix: String = "colour") {
    Row(modifier = modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        wardrobeColourOptions.forEach { option ->
            FilterChip(modifier = Modifier.testTag("$tagPrefix-${option.lowercase().replace(' ', '-')}"), selected = selected.equals(option, true), onClick = { onSelect(option) }, label = { ColourLabel(option) })
        }
    }
}
