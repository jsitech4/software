package com.menstyle.app.ui

import android.app.Application
import android.graphics.Bitmap
import android.net.Uri
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.menstyle.app.data.MenStyleDatabase
import com.menstyle.app.data.OutfitRepository
import com.menstyle.app.data.PreferencesRepository
import com.menstyle.app.data.PlannerRepository
import com.menstyle.app.data.ReminderSettingsEntity
import com.menstyle.app.data.ChecklistItemEntity
import com.menstyle.app.data.CareAnalyticsRepository
import com.menstyle.app.data.CareTaskEntity
import com.menstyle.app.data.TailoringTaskEntity
import com.menstyle.app.data.GarmentWearEventEntity
import com.menstyle.app.data.ShoppingWishEntity
import com.menstyle.app.data.BudgetEntity
import com.menstyle.app.data.WeatherTravelRepository
import com.menstyle.app.data.WeatherSnapshotEntity
import com.menstyle.app.data.CalendarEventEntity
import com.menstyle.app.data.PackingTripEntity
import com.menstyle.app.data.SeedCatalogue
import com.menstyle.app.data.WardrobeMediaStore
import com.menstyle.app.data.WardrobeRepository
import com.menstyle.app.data.OutfitEntity
import com.menstyle.app.data.CoreRepository
import com.menstyle.app.domain.GarmentDraft
import com.menstyle.app.domain.GeneratedOutfit
import com.menstyle.app.domain.GenerationRequest
import com.menstyle.app.domain.GenerationSource
import com.menstyle.app.domain.OutfitGenerator
import com.menstyle.app.domain.WeeklyPlanner
import com.menstyle.app.reminders.ReminderScheduler
import com.menstyle.app.widget.PlannerWidgetProvider
import com.menstyle.app.domain.StylingEngine
import com.menstyle.app.domain.StylingMode
import com.menstyle.app.domain.Personalization
import com.menstyle.app.security.PortableBackupRepository
import com.menstyle.app.vision.LocalPhotoAnalysis
import com.menstyle.app.vision.LocalPhotoVisionAnalyzer
import com.menstyle.app.vision.PixelColourAnalyzer
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import java.io.File
import java.time.DayOfWeek
import java.time.LocalDate

data class MenStyleUiState(
    val catalogue: List<com.menstyle.app.data.CatalogueOutfitEntity> = emptyList(),
    val saved: List<com.menstyle.app.data.SavedOutfitEntity> = emptyList(),
    val scheduled: List<com.menstyle.app.data.ScheduledOutfitEntity> = emptyList(),
    val garments: List<com.menstyle.app.data.GarmentEntity> = emptyList(),
    val strictOffice: Boolean = true,
    val status: String = "Loading your offline catalogue…",
    val wardrobeMessage: String? = null,
    val lastDeletedGarmentId: String? = null,
    val generatedLooks: List<GeneratedOutfit> = emptyList(),
    val generatedSaved: List<OutfitEntity> = emptyList(),
    val generatedFavorites: Set<String> = emptySet(),
    val generationRequest: GenerationRequest = GenerationRequest(GenerationSource.CATALOGUE),
    val generatorMessage: String? = null,
    val reminderSettings: ReminderSettingsEntity = ReminderSettingsEntity(profileId = "local-profile"),
    val checklistItems: List<ChecklistItemEntity> = emptyList(),
    val careTasks: List<CareTaskEntity> = emptyList(),
    val tailoringTasks: List<TailoringTaskEntity> = emptyList(),
    val garmentWear: List<GarmentWearEventEntity> = emptyList(),
    val shoppingWishes: List<ShoppingWishEntity> = emptyList(),
    val budgets: List<BudgetEntity> = emptyList(),
    val careMessage: String? = null,
    val weatherSnapshots: List<WeatherSnapshotEntity> = emptyList(),
    val events: List<CalendarEventEntity> = emptyList(),
    val trips: List<PackingTripEntity> = emptyList(),
    val travelMessage: String? = null,
    val stylePreferences: com.menstyle.app.data.StylePreferencesEntity = com.menstyle.app.data.StylePreferencesEntity(),
    val plannerMessage: String? = null,
    val backupMessage: String? = null,
    val pendingRestore: Boolean = false,
    val photoAnalysis: LocalPhotoAnalysis? = null,
    val visionMessage: String? = null
)

class MenStyleViewModel(application: Application) : AndroidViewModel(application) {
    private val database = MenStyleDatabase.get(application)
    private val repository = OutfitRepository(database.outfits())
    private val wardrobeRepository = WardrobeRepository(database)
    private val plannerRepository = PlannerRepository(database)
    private val careRepository = CareAnalyticsRepository(database)
    private val weatherTravelRepository = WeatherTravelRepository(database)
    private val coreRepository = CoreRepository(database)
    private val mediaStore = WardrobeMediaStore(application)
    private val preferences = PreferencesRepository(application)
    private val backupRepository = PortableBackupRepository(application, database)
    private val photoVision = LocalPhotoVisionAnalyzer(application)
    private val engine = StylingEngine()
    private val generator = OutfitGenerator(engine)
    private val weeklyPlanner = WeeklyPlanner()
    private val wardrobeMessage = MutableStateFlow<String?>(null)
    private val lastDeleted = MutableStateFlow<String?>(null)
    private val generationRequest = MutableStateFlow(GenerationRequest(GenerationSource.CATALOGUE))
    private val rescueExclusion = MutableStateFlow<String?>(null)
    private val generatorMessage = MutableStateFlow<String?>(null)
    private val plannerMessage = MutableStateFlow<String?>(null)
    private val careMessage = MutableStateFlow<String?>(null)
    private val travelMessage = MutableStateFlow<String?>(null)
    private val backupMessage = MutableStateFlow<String?>(null)
    private val photoAnalysis = MutableStateFlow<LocalPhotoAnalysis?>(null)
    private val visionMessage = MutableStateFlow<String?>(null)

    private val baseState = combine(
        repository.catalogue, repository.saved, repository.schedule,
        preferences.strictOffice, wardrobeRepository.activeGarments
    ) { catalogue, saved, scheduled, strict, garments ->
        MenStyleUiState(catalogue, saved, scheduled, garments, strict, "Your data is stored locally on this device.")
    }
    private val generation = combine(repository.catalogue, wardrobeRepository.activeGarments, generationRequest, rescueExclusion) { catalogue, garments, request, excluded ->
        generator.generate(catalogue, garments, request).filterNot { it.stableKey == excluded }
    }
    private val generatedState = combine(baseState, generation, wardrobeRepository.generatedOutfits, wardrobeRepository.generatedFavorites, generationRequest) { base, looks, saved, favorites, request ->
        base.copy(
            generatedLooks = looks,
            generatedSaved = saved,
            generatedFavorites = favorites.map { it.targetId }.toSet(),
            generationRequest = request
        )
    }
    private val plannerState = combine(plannerRepository.settings, plannerRepository.checklists) { settings, items ->
        (settings ?: ReminderSettingsEntity(profileId = "local-profile")) to items
    }
    private val transientUiState = combine(generatedState, wardrobeMessage, lastDeleted, generatorMessage, plannerState) { base, message, deleted, generatorStatus, planner ->
        base.copy(
            wardrobeMessage = message, lastDeletedGarmentId = deleted, generatorMessage = generatorStatus,
            reminderSettings = planner.first, checklistItems = planner.second
        )
    }
    private val careState = combine(careRepository.careTasks, careRepository.tailoringTasks, careRepository.garmentWear, careRepository.wishes, careRepository.budgets) { care, tailoring, wear, wishes, budgets ->
        CareState(care, tailoring, wear, wishes, budgets)
    }
    private val careAwareState = combine(transientUiState, careState, careMessage) { base, care, message ->
        base.copy(careTasks = care.tasks, tailoringTasks = care.tailoring, garmentWear = care.wear, shoppingWishes = care.wishes, budgets = care.budgets, careMessage = message)
    }
    private val travelState = combine(weatherTravelRepository.weather, weatherTravelRepository.events, weatherTravelRepository.trips) { weather, events, trips -> TravelState(weather, events, trips) }
    private val travelAwareState = combine(careAwareState, travelState, travelMessage) { base, travel, message -> base.copy(weatherSnapshots = travel.weather, events = travel.events, trips = travel.trips, travelMessage = message) }
    private val preferenceAwareState = combine(travelAwareState, wardrobeRepository.stylePreferences) { base, stored ->
        val prefs = stored ?: com.menstyle.app.data.StylePreferencesEntity()
        val favourite = prefs.favoriteColors.split(',').map { it.trim().lowercase() }.filter { it.isNotEmpty() }.toSet()
        base.copy(stylePreferences = prefs, generatedLooks = base.generatedLooks.sortedByDescending { if (it.definition.primaryColor.lowercase() in favourite) 1 else 0 })
    }
    val uiState = combine(preferenceAwareState, plannerMessage, backupMessage, photoAnalysis, visionMessage) { base, plannerStatus, backupStatus, analysis, visionStatus ->
        base.copy(
            plannerMessage = plannerStatus, backupMessage = backupStatus, pendingRestore = backupRepository.hasPendingRestore(),
            photoAnalysis = analysis, visionMessage = visionStatus
        )
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), MenStyleUiState())

    init {
        viewModelScope.launch {
            repository.seedIfEmpty()
            wardrobeRepository.initializeLocalProfile()
        }
    }

    fun validation(item: com.menstyle.app.data.CatalogueOutfitEntity) = engine.validate(
        SeedCatalogue.toDefinition(item),
        if (uiState.value.strictOffice) StylingMode.PROFESSIONAL else StylingMode.SMART_CREATIVE,
        uiState.value.strictOffice
    )
    fun save(item: com.menstyle.app.data.CatalogueOutfitEntity) = viewModelScope.launch { repository.save(item.id) }
    fun planNextMonday(item: com.menstyle.app.data.CatalogueOutfitEntity) = viewModelScope.launch {
        val saved = repository.save(item.id)
        var target = LocalDate.now()
        while (target.dayOfWeek != DayOfWeek.MONDAY) target = target.plusDays(1)
        plannerRepository.assign(target.toString(), saved.id)
        ReminderScheduler.scheduleForDate(getApplication(), target, uiState.value.reminderSettings)
        PlannerWidgetProvider.updateAll(getApplication())
    }
    fun setStrictOffice(enabled: Boolean) = viewModelScope.launch { preferences.setStrictOffice(enabled) }

    fun generate(source: GenerationSource, occasion: String, lockedGarmentId: String? = null) {
        rescueExclusion.value = null
        val weather = uiState.value.weatherSnapshots.firstOrNull()
        generationRequest.value = GenerationRequest(
            source, occasion, if (uiState.value.strictOffice) StylingMode.PROFESSIONAL else StylingMode.SMART_CREATIVE,
            uiState.value.strictOffice, lockedGarmentId, weather?.condition, weather?.temperatureC
        )
        generatorMessage.value = weather?.let { "Using saved manual weather: ${it.condition.lowercase()}${it.temperatureC?.let { temperature -> " at $temperature°C" } ?: ""}." }
    }
    fun saveStylePreferences(favourites: String, avoided: String, fits: String, workplace: String) = viewModelScope.launch {
        wardrobeRepository.saveStylePreferences(favourites, avoided, fits, workplace)
    }
    fun resetStylePreferences() = viewModelScope.launch { wardrobeRepository.resetStylePreferences() }

    fun rescue(current: GeneratedOutfit) {
        rescueExclusion.value = current.stableKey
        generationRequest.value = generationRequest.value.copy(lockedGarmentId = null)
        generatorMessage.value = "Unavailable-item rescue removed the lock and ranked compatible replacements."
    }

    fun saveGenerated(current: GeneratedOutfit, favorite: Boolean = false) = viewModelScope.launch {
        runCatching {
            val id = wardrobeRepository.saveGeneratedOutfit(
                current.definition.name,
                if (current.source == GenerationSource.CATALOGUE) "GENERATED_CATALOGUE" else "GENERATED_WARDROBE",
                current.garmentIdsBySlot,
                current.catalogueOutfitId
            )
            if (favorite) wardrobeRepository.setGeneratedFavorite(id, true)
            // A generated catalogue combination is also a saved visual catalogue look, so the
            // existing planner can schedule its exact validated preview and checklist.
            current.catalogueOutfitId?.let { repository.save(it) }
            id
        }.onSuccess { id -> generatorMessage.value = if (current.catalogueOutfitId != null) {
            if (favorite) "Generated outfit saved, favourited and ready in Weekly Planner." else "Generated outfit saved and ready in Weekly Planner."
        } else if (favorite) "Generated outfit saved and favourited offline." else "Generated outfit saved offline." }
            .onFailure { generatorMessage.value = it.message ?: "Could not save this generated outfit." }
    }

    fun duplicateGenerated(outfit: OutfitEntity) = viewModelScope.launch {
        runCatching { wardrobeRepository.duplicateGeneratedOutfit(outfit) }
            .onSuccess { generatorMessage.value = "Saved outfit duplicated offline." }
            .onFailure { generatorMessage.value = it.message ?: "Could not duplicate this outfit." }
    }

    fun editGenerated(outfit: OutfitEntity) = viewModelScope.launch {
        val pieces = wardrobeRepository.generatedOutfitPieces(outfit.id)
        val source = if (outfit.source == "GENERATED_WARDROBE") GenerationSource.OWNED_WARDROBE else GenerationSource.CATALOGUE
        val lock = pieces.firstOrNull { it.garmentId != null }?.garmentId
        rescueExclusion.value = null
        generationRequest.value = GenerationRequest(
            source, GenerationRequest.ANY_OCCASION,
            if (uiState.value.strictOffice) StylingMode.PROFESSIONAL else StylingMode.SMART_CREATIVE,
            uiState.value.strictOffice, lock,
            uiState.value.weatherSnapshots.firstOrNull()?.condition,
            uiState.value.weatherSnapshots.firstOrNull()?.temperatureC
        )
        generatorMessage.value = if (source == GenerationSource.OWNED_WARDROBE && lock != null) {
            "Saved outfit opened for editing with one owned garment locked. Regenerate or change the lock."
        } else "Saved catalogue recipe opened for editing. Choose occasion and regenerate approved alternatives."
    }

    fun toggleGeneratedFavorite(outfitId: String, currentlyFavorite: Boolean) = viewModelScope.launch {
        wardrobeRepository.setGeneratedFavorite(outfitId, !currentlyFavorite)
        generatorMessage.value = if (currentlyFavorite) "Favourite removed." else "Outfit marked as favourite."
    }

    fun shareGenerated(context: android.content.Context, current: GeneratedOutfit) {
        runCatching { OutfitExporter.share(context, current, uiState.value.garments) }
            .onFailure { generatorMessage.value = it.message ?: "Could not export this outfit image." }
    }

    fun assignPlan(dateIso: String, savedOutfitId: String) = viewModelScope.launch {
        runCatching {
            plannerRepository.assign(dateIso, savedOutfitId)
            ReminderScheduler.scheduleForDate(getApplication(), LocalDate.parse(dateIso), uiState.value.reminderSettings)
            PlannerWidgetProvider.updateAll(getApplication())
        }.onSuccess { plannerMessage.value = "Outfit assigned locally with a preparation checklist." }
            .onFailure { plannerMessage.value = it.message ?: "Could not assign this outfit." }
    }

    fun removePlan(dateIso: String) = viewModelScope.launch {
        plannerRepository.remove(dateIso)
        ReminderScheduler.cancelForDate(getApplication(), LocalDate.parse(dateIso))
        PlannerWidgetProvider.updateAll(getApplication())
        plannerMessage.value = "Planned outfit and its reminders were removed."
    }

    fun autoPlanWeek(start: LocalDate) = viewModelScope.launch {
        runCatching {
            val currentIds = uiState.value.scheduled.mapNotNull { scheduled ->
                val catalogueId = uiState.value.saved.firstOrNull { it.id == scheduled.savedOutfitId }?.catalogueId
                catalogueId?.let { LocalDate.parse(scheduled.dateIso) to it }
            }.toMap()
            val plan = weeklyPlanner.plan(start, uiState.value.catalogue, currentIds) { validation(it).approved }
            plan.forEach { (date, catalogueId) ->
                val saved = repository.save(catalogueId)
                plannerRepository.assign(date.toString(), saved.id)
            }
            ReminderScheduler.reschedule(getApplication(), plannerRepository.schedules.first(), uiState.value.reminderSettings)
            PlannerWidgetProvider.updateAll(getApplication())
            plan.size
        }.onSuccess { count -> plannerMessage.value = "Generated and saved $count rotation-aware daily outfits." }
            .onFailure { plannerMessage.value = it.message ?: "Could not build the weekly plan." }
    }

    fun autoPlanWeekDate(dateIso: String) {
        runCatching { LocalDate.parse(dateIso) }
            .onSuccess(::autoPlanWeek)
            .onFailure { plannerMessage.value = "Use a valid YYYY-MM-DD start date." }
    }

    fun setChecklistChecked(item: ChecklistItemEntity, checked: Boolean) = viewModelScope.launch {
        plannerRepository.setChecklistChecked(item.id, item.scheduledDateIso, checked)
    }

    fun saveReminderSettings(eveningEnabled: Boolean, eveningMinute: Int, morningEnabled: Boolean, morningMinute: Int, weekdaysCsv: String) = viewModelScope.launch {
        runCatching {
            val settings = ReminderSettingsEntity("local-profile", eveningEnabled, eveningMinute, morningEnabled, morningMinute, weekdaysCsv)
            plannerRepository.saveReminderSettings(settings)
            ReminderScheduler.reschedule(getApplication(), plannerRepository.schedules.first(), settings)
        }.onSuccess { plannerMessage.value = "Local reminder settings saved and future planned reminders rescheduled." }
            .onFailure { plannerMessage.value = it.message ?: "Could not save reminder settings." }
    }

    fun saveGarment(draft: GarmentDraft, pickerUri: Uri? = null, capturedFile: File? = null) = viewModelScope.launch {
        runCatching {
            val id = wardrobeRepository.saveGarment(draft)
            val storedPath = when {
                pickerUri != null -> mediaStore.importPhoto(pickerUri)
                capturedFile != null -> mediaStore.importCaptured(capturedFile)
                else -> null
            }
            if (storedPath != null && !wardrobeRepository.attachImage(id, storedPath)) {
                mediaStore.deleteIfManaged(storedPath)
                error("The garment no longer exists.")
            }
            id
        }.onSuccess {
            wardrobeMessage.value = if (draft.id == null) "Garment saved locally." else "Garment changes saved locally."
        }.onFailure {
            wardrobeMessage.value = it.message ?: "Could not save this garment."
        }
    }

    fun deleteGarment(id: String) = viewModelScope.launch {
        runCatching { wardrobeRepository.softDelete(id) }
            .onSuccess { lastDeleted.value = id; wardrobeMessage.value = "Garment moved to local trash. You can restore it." }
            .onFailure { wardrobeMessage.value = it.message ?: "Could not delete this garment." }
    }

    fun restoreLastDeleted() = viewModelScope.launch {
        val id = lastDeleted.value ?: return@launch
        runCatching { wardrobeRepository.restore(id) }
            .onSuccess { lastDeleted.value = null; wardrobeMessage.value = "Garment restored." }
            .onFailure { wardrobeMessage.value = it.message ?: "Could not restore this garment." }
    }

    fun saveMeasurements(label: String, chest: String, waist: String, inseam: String) = viewModelScope.launch {
        fun parse(value: String) = value.trim().ifBlank { null }?.toDoubleOrNull()
        runCatching {
            wardrobeRepository.saveMeasurements(label, parse(chest), parse(waist), parse(inseam))
        }.onSuccess {
            wardrobeMessage.value = "Measurement profile stored locally."
        }.onFailure {
            wardrobeMessage.value = it.message ?: "Measurements must be numeric centimetre values."
        }
    }

    fun clearWardrobeMessage() { wardrobeMessage.value = null }

    fun analysePhoto(uri: Uri) = viewModelScope.launch {
        visionMessage.value = "Analysing visible pixels locally…"
        runCatching { photoVision.analyse(uri) }
            .onSuccess {
                photoAnalysis.value = it
                visionMessage.value = "Colour analysis finished on this device. The photo was not uploaded or stored."
            }
            .onFailure {
                photoAnalysis.value = null
                visionMessage.value = it.message ?: "The selected photo could not be analysed. Choose colour and category manually."
            }
    }

    fun analysePhoto(bitmap: Bitmap) = viewModelScope.launch {
        visionMessage.value = "Analysing visible pixels locally…"
        runCatching {
            val pixels = IntArray(bitmap.width * bitmap.height)
            bitmap.getPixels(pixels, 0, bitmap.width, 0, 0, bitmap.width, bitmap.height)
            PixelColourAnalyzer.analyse(pixels)
        }.onSuccess {
            photoAnalysis.value = it
            visionMessage.value = "Camera preview analysed on this device. It was not uploaded or stored."
        }.onFailure {
            photoAnalysis.value = null
            visionMessage.value = it.message ?: "The camera preview could not be analysed. Choose colour and category manually."
        }
    }

    fun clearPhotoAnalysis() { photoAnalysis.value = null; visionMessage.value = null }

    fun addCare(garmentId: String, taskType: String, notes: String) = viewModelScope.launch {
        runCatching { careRepository.addCare(garmentId, taskType, null, notes) }
            .onSuccess { careMessage.value = "$taskType added; the garment is now unavailable until completed." }
            .onFailure { careMessage.value = it.message ?: "Could not add care task." }
    }
    fun completeCare(taskId: String) = viewModelScope.launch {
        runCatching { careRepository.completeCare(taskId) }
            .onSuccess { careMessage.value = "Care task completed and availability recalculated." }
            .onFailure { careMessage.value = it.message ?: "Could not complete care task." }
    }
    fun addTailoring(garmentId: String, taskType: String, notes: String) = viewModelScope.launch {
        runCatching { careRepository.addTailoring(garmentId, taskType, null, notes) }
            .onSuccess { careMessage.value = "Tailoring record saved locally." }
            .onFailure { careMessage.value = it.message ?: "Could not save tailoring record." }
    }
    fun recordWear(garmentId: String) = viewModelScope.launch {
        runCatching { careRepository.recordWear(garmentId, LocalDate.now().toString(), "Recorded manually") }
            .onSuccess { careMessage.value = "Wear recorded. Cost per wear now uses this real event." }
            .onFailure { careMessage.value = it.message ?: "Could not record wear." }
    }
    fun recordOutfitFeedback(outfitId: String, comfort: Int, fit: Int, confidence: Int, satisfaction: Int, comment: String) = viewModelScope.launch {
        runCatching { coreRepository.recordOutfitFeedback(outfitId, comfort, fit, confidence, satisfaction, comment) }
            .onSuccess { careMessage.value = "Feedback saved locally. It only affects soft preference ranking." }
            .onFailure { careMessage.value = it.message ?: "Could not save outfit feedback." }
    }
    fun saveWish(name: String, category: String, naira: String) = viewModelScope.launch {
        runCatching { careRepository.saveWish(name, category, naira.trim().ifBlank { null }?.toLongOrNull()?.times(100)) }
            .onSuccess { careMessage.value = "Shopping wish saved locally. Price is your entered estimate, not a live quote." }
            .onFailure { careMessage.value = it.message ?: "Could not save shopping wish." }
    }
    fun markWishPurchased(wish: ShoppingWishEntity) = viewModelScope.launch { careRepository.markWishPurchased(wish) }
    fun saveBudget(name: String, naira: String) = viewModelScope.launch {
        runCatching { careRepository.saveBudget(name, (naira.toLongOrNull() ?: 0L) * 100) }
            .onSuccess { careMessage.value = "Budget saved locally." }
            .onFailure { careMessage.value = it.message ?: "Could not save budget." }
    }
    fun saveManualWeather(destination: String, temp: String, condition: String) = viewModelScope.launch { runCatching { weatherTravelRepository.saveManualWeather(destination, temp.toDoubleOrNull(), condition) }.onSuccess { travelMessage.value = "Manual weather saved locally; no location permission used." }.onFailure { travelMessage.value = it.message } }
    fun saveEvent(title: String, type: String) = viewModelScope.launch { runCatching { weatherTravelRepository.saveEvent(title, type, System.currentTimeMillis()) }.onSuccess { travelMessage.value = "Local event and dress code saved." }.onFailure { travelMessage.value = it.message } }
    fun createTrip(name: String, destination: String, days: String, condition: String) = viewModelScope.launch { runCatching { weatherTravelRepository.createTrip(name, destination, days.toIntOrNull() ?: 0, condition) }.onSuccess { travelMessage.value = "Offline packing list created from clean, weather-suitable garments." }.onFailure { travelMessage.value = it.message } }

    fun exportPortableBackup(uri: Uri, passphrase: CharArray) = viewModelScope.launch {
        runCatching { backupRepository.export(uri, passphrase) }
            .onSuccess { backupMessage.value = "Encrypted backup exported with ${it.mediaCount} private photo(s). Keep the passphrase safe." }
            .onFailure { backupMessage.value = it.message ?: "Could not export the encrypted backup." }
            .also { passphrase.fill('\u0000') }
    }

    fun stagePortableRestore(uri: Uri, passphrase: CharArray) = viewModelScope.launch {
        runCatching { backupRepository.validateAndStage(uri, passphrase) }
            .onSuccess { backupMessage.value = "Backup verified. Review your current data, then apply the restore." }
            .onFailure { backupMessage.value = it.message ?: "Could not verify this backup." }
            .also { passphrase.fill('\u0000') }
    }

    fun discardPendingRestore() { backupRepository.discardPendingRestore(); backupMessage.value = "Pending restore discarded." }
    fun applyPendingRestore() = viewModelScope.launch {
        runCatching { backupRepository.applyPendingRestore() }
            .onSuccess { backupRepository.restartApplication() }
            .onFailure { backupMessage.value = it.message ?: "Could not apply the restore. Your current data was kept." }
    }
    fun eraseAllLocalData() = viewModelScope.launch {
        runCatching {
            backupRepository.eraseAllLocalData()
            preferences.clearAll()
        }.onSuccess { backupRepository.restartApplication() }
            .onFailure { backupMessage.value = it.message ?: "Could not erase local data." }
    }
}

private data class CareState(val tasks: List<CareTaskEntity>, val tailoring: List<TailoringTaskEntity>, val wear: List<GarmentWearEventEntity>, val wishes: List<ShoppingWishEntity>, val budgets: List<BudgetEntity>)
private data class TravelState(val weather: List<WeatherSnapshotEntity>, val events: List<CalendarEventEntity>, val trips: List<PackingTripEntity>)
