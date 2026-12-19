package com.menstyle.app.security

import android.content.Context
import java.io.File

data class BackupManifest(val name: String, val checksum: String)
/** Atomic encrypted archive I/O. Restore returns verified plaintext; callers must apply it transactionally. */
class BackupArchiveStore(private val context: Context, private val keys: BackupKeyStore = BackupKeyStore()) {
    private val root = File(context.filesDir, "encrypted-backups").apply { mkdirs() }
    fun write(name: String, payload: ByteArray): BackupManifest {
        require(name.matches(Regex("[A-Za-z0-9_.-]+"))) { "Unsafe backup name." }
        val archive = EncryptedBackup.encrypt(payload, keys.getOrCreate())
        val target = File(root, "$name.msb"); val temp = File(root, "$name.tmp")
        temp.writeBytes(archive); require(temp.renameTo(target)) { "Could not finalize backup." }
        return BackupManifest(target.name, EncryptedBackup.sha256(archive))
    }
    fun read(manifest: BackupManifest): ByteArray {
        require(manifest.name.matches(Regex("[A-Za-z0-9_.-]+\\.msb"))) { "Unsafe backup path." }
        val file = File(root, manifest.name).canonicalFile
        require(file.parentFile == root.canonicalFile && file.isFile) { "Backup is unavailable." }
        val archive = file.readBytes(); require(EncryptedBackup.verify(archive, manifest.checksum)) { "Backup integrity check failed." }
        return EncryptedBackup.decrypt(archive, keys.getOrCreate())
    }
    /** Validates every cryptographic and schema boundary before a repository is allowed to mutate data. */
    fun validateForRestore(manifest: BackupManifest): LocalBackupManifest = BackupManifestCodec.decode(read(manifest))
}
