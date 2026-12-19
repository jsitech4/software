package com.menstyle.app.security

import android.content.Context
import android.content.Intent
import com.menstyle.app.MainActivity
import com.menstyle.app.data.BackupMetadataEntity
import com.menstyle.app.data.MenStyleDatabase
import java.io.File
import java.util.UUID
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

data class PortableBackupResult(val checksum: String, val mediaCount: Int)

/** Local export/import only. No network request, account lookup or cloud upload occurs here. */
class PortableBackupRepository(
    private val context: Context,
    private val database: MenStyleDatabase
) {
    private val mediaRoot = File(context.filesDir, "wardrobe-images")
    private val pendingRoot = File(context.noBackupFilesDir, "pending-restore")

    suspend fun export(uri: android.net.Uri, passphrase: CharArray): PortableBackupResult = withContext(Dispatchers.IO) {
        // Checkpoint before reading the main database file. A checkpoint cannot reliably run
        // inside a Room transaction, because it needs to flush the WAL independently.
        val databaseBytes = PrivateDatabaseSnapshot(context).exportBytes(database)
        val media = mediaRoot.listFiles().orEmpty().filter { it.isFile && it.name.matches(Regex("[A-Za-z0-9_.-]+")) }
            .associate { it.name to it.readBytes() }
        val archive = PortableBackup.create(databaseBytes, media, passphrase)
        context.contentResolver.openOutputStream(uri, "wt")?.use { it.write(archive); it.flush() }
            ?: throw IllegalStateException("Unable to write the selected backup file.")
        val checksum = PortableBackup.sha256(archive)
        database.core().backup(BackupMetadataEntity(UUID.randomUUID().toString(), 1, "portable-export.msb", checksum, true))
        PortableBackupResult(checksum, media.size)
    }

    suspend fun validateAndStage(uri: android.net.Uri, passphrase: CharArray): PortableBackupResult = withContext(Dispatchers.IO) {
        val archive = context.contentResolver.openInputStream(uri)?.use { it.readBytes() }
            ?: throw IllegalArgumentException("Unable to read the selected backup file.")
        val bundle = PortableBackup.open(archive, passphrase)
        stage(bundle)
        PortableBackupResult(PortableBackup.sha256(archive), bundle.media.size)
    }

    fun hasPendingRestore(): Boolean = File(pendingRoot, "database.db").isFile

    /** Applies only a fully validated staged restore. The caller must recreate the app immediately. */
    fun applyPendingRestore() {
        val stagedDatabase = File(pendingRoot, "database.db")
        require(stagedDatabase.isFile && stagedDatabase.length() > 0) { "No verified restore is ready." }
        MenStyleDatabase.closeAndReset()
        val databaseFile = context.getDatabasePath("menstyle.db")
        val oldDatabase = File(context.noBackupFilesDir, "menstyle.pre-restore.db")
        databaseFile.parentFile?.mkdirs()
        if (databaseFile.isFile) databaseFile.copyTo(oldDatabase, overwrite = true)
        copyAtomically(stagedDatabase, databaseFile)
        File(databaseFile.path + "-wal").delete(); File(databaseFile.path + "-shm").delete()
        val stagedMedia = File(pendingRoot, "media")
        val oldMedia = File(context.noBackupFilesDir, "wardrobe-images.pre-restore")
        if (oldMedia.exists()) oldMedia.deleteRecursively()
        if (mediaRoot.exists() && !mediaRoot.renameTo(oldMedia)) throw IllegalStateException("Could not prepare existing photographs for restore.")
        try {
            if (stagedMedia.exists()) copyDirectory(stagedMedia, mediaRoot)
            pendingRoot.deleteRecursively()
        } catch (error: Exception) {
            if (oldMedia.exists()) { mediaRoot.deleteRecursively(); oldMedia.renameTo(mediaRoot) }
            throw error
        }
    }

    fun discardPendingRestore() { if (pendingRoot.exists()) pendingRoot.deleteRecursively() }

    /** Erases only MenStyle-owned local records, private photos, staged restores and local archives. */
    fun eraseAllLocalData() {
        MenStyleDatabase.closeAndReset()
        val databaseFile = context.getDatabasePath("menstyle.db")
        listOf(databaseFile, File(databaseFile.path + "-wal"), File(databaseFile.path + "-shm")).forEach { it.delete() }
        listOf(mediaRoot, pendingRoot, File(context.filesDir, "encrypted-backups"), File(context.noBackupFilesDir, "menstyle.pre-restore.db"), File(context.noBackupFilesDir, "wardrobe-images.pre-restore")).forEach {
            if (it.exists()) it.deleteRecursively()
        }
        BackupKeyStore().delete()
    }

    private fun stage(bundle: PortableBackup.Bundle) {
        discardPendingRestore()
        PrivateDatabaseSnapshot(context).validateRestoreDatabase(bundle.database)
        pendingRoot.mkdirs()
        File(pendingRoot, "database.db").writeBytes(bundle.database)
        val stagedMedia = File(pendingRoot, "media").apply { mkdirs() }
        bundle.media.forEach { (name, bytes) -> File(stagedMedia, name).writeBytes(bytes) }
    }

    private fun copyDirectory(from: File, to: File) {
        to.mkdirs()
        from.listFiles().orEmpty().forEach { file ->
            require(file.isFile && file.name.matches(Regex("[A-Za-z0-9_.-]+"))) { "Unsafe staged media file." }
            copyAtomically(file, File(to, file.name))
        }
    }

    private fun copyAtomically(from: File, to: File) {
        val temp = File(to.parentFile, ".${to.name}.tmp")
        from.copyTo(temp, overwrite = true)
        // File.renameTo does not replace an existing target on every Android filesystem.
        if (to.exists() && !to.delete()) error("Could not replace restored data.")
        require(temp.renameTo(to)) { "Could not finalize restored data." }
    }

    fun restartApplication() {
        val intent = Intent(context, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK)
        context.startActivity(intent)
    }
}
