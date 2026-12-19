package com.menstyle.app.security

import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.DataInputStream
import java.io.DataOutputStream
import java.security.MessageDigest
import java.security.SecureRandom
import java.security.spec.KeySpec
import java.util.zip.ZipEntry
import java.util.zip.ZipInputStream
import java.util.zip.ZipOutputStream
import javax.crypto.Cipher
import javax.crypto.SecretKeyFactory
import javax.crypto.spec.GCMParameterSpec
import javax.crypto.spec.PBEKeySpec
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json

/**
 * Password-protected portable backup format. Unlike the device-only keystore archive, this format
 * can be restored on another device only by someone who knows the archive passphrase.
 */
object PortableBackup {
    private const val FORMAT_VERSION = 1
    private const val SALT_BYTES = 16
    private const val IV_BYTES = 12
    private const val ITERATIONS = 210_000
    private val magic = byteArrayOf('M'.code.toByte(), 'S'.code.toByte(), 'B'.code.toByte(), '2'.code.toByte())
    private val json = Json { ignoreUnknownKeys = false; encodeDefaults = true }

    @Serializable
    data class Manifest(
        val schemaVersion: Int = FORMAT_VERSION,
        val createdAt: Long,
        val databaseChecksum: String,
        val media: List<MediaEntry>
    )

    @Serializable
    data class MediaEntry(val name: String, val checksum: String, val bytes: Long)

    data class Bundle(val database: ByteArray, val media: Map<String, ByteArray>, val manifest: Manifest)

    fun create(database: ByteArray, media: Map<String, ByteArray>, passphrase: CharArray, now: Long = System.currentTimeMillis()): ByteArray {
        require(database.isNotEmpty()) { "Backup database is empty." }
        validatePassphrase(passphrase)
        val safeMedia = media.toSortedMap().also { files -> files.keys.forEach(::requireSafeMediaName) }
        val manifest = Manifest(
            createdAt = now,
            databaseChecksum = sha256(database),
            media = safeMedia.map { (name, bytes) -> MediaEntry(name, sha256(bytes), bytes.size.toLong()) }
        )
        val plaintext = ByteArrayOutputStream().use { output ->
            ZipOutputStream(output).use { zip ->
                writeZip(zip, "manifest.json", json.encodeToString(Manifest.serializer(), manifest).encodeToByteArray())
                writeZip(zip, "database.db", database)
                safeMedia.forEach { (name, bytes) -> writeZip(zip, "media/$name", bytes) }
            }
            output.toByteArray()
        }
        return encrypt(plaintext, passphrase)
    }

    fun open(archive: ByteArray, passphrase: CharArray): Bundle {
        validatePassphrase(passphrase)
        val entries = unzip(decrypt(archive, passphrase))
        val manifest = entries.remove("manifest.json")?.let { json.decodeFromString(Manifest.serializer(), it.decodeToString()) }
            ?: throw IllegalArgumentException("Backup manifest is missing.")
        require(manifest.schemaVersion == FORMAT_VERSION) { "Unsupported backup schema." }
        val database = entries.remove("database.db") ?: throw IllegalArgumentException("Backup database is missing.")
        require(sha256(database) == manifest.databaseChecksum) { "Backup database integrity check failed." }
        val media = linkedMapOf<String, ByteArray>()
        manifest.media.forEach { expected ->
            requireSafeMediaName(expected.name)
            val bytes = entries.remove("media/${expected.name}") ?: throw IllegalArgumentException("Backup media is missing: ${expected.name}")
            require(bytes.size.toLong() == expected.bytes && sha256(bytes) == expected.checksum) { "Backup media integrity check failed." }
            media[expected.name] = bytes
        }
        require(entries.isEmpty()) { "Backup contains unexpected files." }
        return Bundle(database, media, manifest)
    }

    fun sha256(bytes: ByteArray): String = MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }

    private fun encrypt(plaintext: ByteArray, passphrase: CharArray): ByteArray {
        val salt = ByteArray(SALT_BYTES).also(SecureRandom()::nextBytes)
        val iv = ByteArray(IV_BYTES).also(SecureRandom()::nextBytes)
        val encrypted = Cipher.getInstance("AES/GCM/NoPadding").apply {
            init(Cipher.ENCRYPT_MODE, deriveKey(passphrase, salt), GCMParameterSpec(128, iv))
        }.doFinal(plaintext)
        return ByteArrayOutputStream().use { output ->
            DataOutputStream(output).use { data ->
                data.write(magic); data.writeByte(FORMAT_VERSION); data.write(salt); data.write(iv); data.write(encrypted)
            }
            output.toByteArray()
        }
    }

    private fun decrypt(archive: ByteArray, passphrase: CharArray): ByteArray = try {
        DataInputStream(ByteArrayInputStream(archive)).use { input ->
            val foundMagic = ByteArray(magic.size).also(input::readFully)
            require(foundMagic.contentEquals(magic) && input.readUnsignedByte() == FORMAT_VERSION) { "Unsupported backup archive." }
            val salt = ByteArray(SALT_BYTES).also(input::readFully)
            val iv = ByteArray(IV_BYTES).also(input::readFully)
            val cipherText = input.readBytes().also { require(it.size >= 16) { "Backup archive is truncated." } }
            Cipher.getInstance("AES/GCM/NoPadding").apply {
                init(Cipher.DECRYPT_MODE, deriveKey(passphrase, salt), GCMParameterSpec(128, iv))
            }.doFinal(cipherText)
        }
    } catch (exception: Exception) {
        if (exception is IllegalArgumentException) throw exception
        throw IllegalArgumentException("Backup cannot be decrypted. Check the passphrase and archive.", exception)
    }

    private fun deriveKey(passphrase: CharArray, salt: ByteArray): javax.crypto.SecretKey {
        val spec: KeySpec = PBEKeySpec(passphrase, salt, ITERATIONS, 256)
        return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).let { javax.crypto.spec.SecretKeySpec(it.encoded, "AES") }
    }

    private fun unzip(bytes: ByteArray): MutableMap<String, ByteArray> {
        val entries = linkedMapOf<String, ByteArray>()
        ZipInputStream(ByteArrayInputStream(bytes)).use { zip ->
            while (true) {
                val entry = zip.nextEntry ?: break
                require(!entry.isDirectory && entry.size <= 40L * 1024L * 1024L) { "Unsafe backup entry." }
                val name = entry.name
                require(name == "manifest.json" || name == "database.db" || (name.startsWith("media/") && name.substringAfter("media/").let { it.isNotEmpty() && !it.contains('/') && !it.contains('\\') && !it.contains("..") })) { "Unsafe backup entry." }
                require(entries.put(name, zip.readBytes()) == null) { "Duplicate backup entry." }
            }
        }
        return entries
    }

    private fun writeZip(zip: ZipOutputStream, name: String, bytes: ByteArray) {
        zip.putNextEntry(ZipEntry(name)); zip.write(bytes); zip.closeEntry()
    }

    private fun requireSafeMediaName(name: String) = require(name.matches(Regex("[A-Za-z0-9_.-]+"))) { "Unsafe media path in backup." }
    private fun validatePassphrase(passphrase: CharArray) = require(passphrase.size >= 12) { "Use a backup passphrase with at least 12 characters." }
}
