package com.menstyle.app.data

import android.content.Context
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map

private val Context.settingsDataStore by preferencesDataStore(name = "settings")

class PreferencesRepository(private val context: Context) {
    private val strictOfficeKey = booleanPreferencesKey("strict_office")
    val strictOffice: Flow<Boolean> = context.settingsDataStore.data.map { it[strictOfficeKey] ?: true }
    suspend fun setStrictOffice(enabled: Boolean) { context.settingsDataStore.edit { it[strictOfficeKey] = enabled } }
    suspend fun clearAll() { context.settingsDataStore.edit { preferences -> preferences.clear() } }
}
