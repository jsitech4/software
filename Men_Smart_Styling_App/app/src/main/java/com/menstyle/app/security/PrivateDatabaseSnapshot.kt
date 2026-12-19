package com.menstyle.app.security

import android.content.Context
import android.database.sqlite.SQLiteDatabase
import androidx.room.RoomDatabase
import java.io.File

/** App-private snapshot staging only. Database replacement is deliberately left to a closed Room instance. */
class PrivateDatabaseSnapshot(private val context: Context) {
    private val database get() = context.getDatabasePath("menstyle.db").canonicalFile
    fun exportBytes(room: RoomDatabase): ByteArray {
        require(database.parentFile == context.getDatabasePath("menstyle.db").canonicalFile.parentFile && database.isFile) { "Local database is unavailable." }
        room.openHelper.writableDatabase.query("PRAGMA wal_checkpoint(FULL)").close()
        return database.readBytes()
    }
    fun stageRestore(bytes: ByteArray): File {
        require(bytes.isNotEmpty()) { "Backup database is empty." }
        val staging = File(context.noBackupFilesDir, "menstyle.restore.staged").canonicalFile
        staging.writeBytes(bytes); return staging
    }

    /** Verifies that an authenticated archive contains a readable, compatible SQLite database. */
    fun validateRestoreDatabase(bytes: ByteArray) {
        require(bytes.isNotEmpty()) { "Backup database is empty." }
        val candidate = File(context.noBackupFilesDir, "menstyle.restore.validation.db")
        try {
            candidate.writeBytes(bytes)
            val database = SQLiteDatabase.openDatabase(candidate.path, null, SQLiteDatabase.OPEN_READONLY)
            try {
                require(database.version in 1..8) { "This backup database version is not compatible with this MenStyle build." }
                database.rawQuery("PRAGMA integrity_check", null).use { cursor ->
                    require(cursor.moveToFirst() && cursor.getString(0) == "ok") { "Backup database integrity check failed." }
                }
            } finally { database.close() }
        } catch (error: IllegalArgumentException) {
            throw error
        } catch (error: Exception) {
            throw IllegalArgumentException("Backup database is not a readable SQLite archive.", error)
        } finally {
            candidate.delete()
        }
    }
    fun discardStagedRestore() { File(context.noBackupFilesDir, "menstyle.restore.staged").delete() }
}
