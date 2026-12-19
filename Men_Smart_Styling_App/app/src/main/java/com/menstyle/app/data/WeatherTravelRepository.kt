package com.menstyle.app.data

import androidx.room.withTransaction
import com.menstyle.app.domain.PackingPlanner
import kotlinx.coroutines.flow.Flow
import java.util.UUID

/** Optional connector boundary: no network or location access is used by the offline implementation. */
interface WeatherGateway { suspend fun refresh(destination: String): Result<WeatherSnapshotEntity> }
class UnconfiguredWeatherGateway : WeatherGateway { override suspend fun refresh(destination: String): Result<WeatherSnapshotEntity> = Result.failure(IllegalStateException("No live weather provider is configured. Use manual weather.")) }
interface CalendarGateway { suspend fun importEvents(): Result<List<CalendarEventEntity>> }
class UnconfiguredCalendarGateway : CalendarGateway { override suspend fun importEvents(): Result<List<CalendarEventEntity>> = Result.failure(IllegalStateException("Calendar import is not configured or authorized.")) }

class WeatherTravelRepository(private val database: MenStyleDatabase) {
    private val core = database.core(); private val wardrobe = database.wardrobe()
    val weather: Flow<List<WeatherSnapshotEntity>> = core.weatherSnapshots()
    val events: Flow<List<CalendarEventEntity>> = core.events()
    val trips: Flow<List<PackingTripEntity>> = core.trips()
    suspend fun saveManualWeather(destination: String, temperatureC: Double?, condition: String) {
        require(destination.trim().isNotEmpty() && condition in setOf("HOT", "MILD", "COOL", "RAIN")) { "Enter a destination and a supported manual condition." }
        core.weather(WeatherSnapshotEntity(UUID.randomUUID().toString(), destination.trim(), System.currentTimeMillis(), temperatureC, condition, "MANUAL", null))
    }
    suspend fun saveEvent(title: String, eventType: String, startsAt: Long) {
        require(title.trim().isNotEmpty()) { "Event needs a title." }
        core.calendarEvent(CalendarEventEntity(UUID.randomUUID().toString(), title.trim(), null, startsAt, null, com.menstyle.app.domain.WeatherStyling.eventDressCode(eventType), "LOCAL"))
    }
    suspend fun createTrip(name: String, destination: String, days: Int, condition: String) {
        require(name.trim().isNotEmpty() && destination.trim().isNotEmpty()) { "Trip name and destination are required." }
        val now = System.currentTimeMillis(); val trip = PackingTripEntity(UUID.randomUUID().toString(), name.trim(), destination.trim(), now, now + days.coerceIn(1, 30) * 86_400_000L, "Manual weather: $condition")
        val selected = PackingPlanner.select(wardrobe.activeGarmentsNow(), days, condition)
        database.withTransaction { core.trip(trip); selected.forEach { garment -> core.packing(PackingItemEntity(UUID.randomUUID().toString(), trip.id, garment.id, garment.name)) } }
    }
    suspend fun setPacked(itemId: String, packed: Boolean) = core.setPacked(itemId, packed, System.currentTimeMillis())
}
