package com.menstyle.app.security

import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json

/** Small versioned manifest codec; filenames are relative and validated before any restore copy. */
@Serializable
data class LocalBackupManifest(val schemaVersion: Int = 1, val createdAt: Long, val mediaFiles: List<String>)
object BackupManifestCodec {
    private val json = Json { ignoreUnknownKeys = false; encodeDefaults = true }

    fun encode(value: LocalBackupManifest): ByteArray = json.encodeToString(LocalBackupManifest.serializer(), value).encodeToByteArray()

    fun decode(bytes: ByteArray): LocalBackupManifest {
        val manifest = json.decodeFromString(LocalBackupManifest.serializer(), bytes.decodeToString())
        require(manifest.schemaVersion == 1) { "Unsupported backup schema." }
        require(manifest.mediaFiles.all { it.matches(Regex("[A-Za-z0-9_.-]+")) }) { "Unsafe media path in backup." }
        return manifest
    }
}
