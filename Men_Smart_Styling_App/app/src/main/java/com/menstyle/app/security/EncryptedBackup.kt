package com.menstyle.app.security

import java.security.MessageDigest
import java.security.SecureRandom
import javax.crypto.Cipher
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/** Versioned, authenticated local backup payload. The caller stores the key in Android Keystore. */
object EncryptedBackup {
    private const val VERSION: Byte = 1
    private const val IV_BYTES = 12
    fun encrypt(plain: ByteArray, key: SecretKey): ByteArray {
        val iv = ByteArray(IV_BYTES).also { SecureRandom().nextBytes(it) }
        val cipher = Cipher.getInstance("AES/GCM/NoPadding").apply { init(Cipher.ENCRYPT_MODE, key, GCMParameterSpec(128, iv)) }
        val body = cipher.doFinal(plain)
        return byteArrayOf(VERSION) + iv + body
    }
    fun decrypt(archive: ByteArray, key: SecretKey): ByteArray {
        require(archive.size > IV_BYTES + 17 && archive[0] == VERSION) { "Unsupported or corrupt backup archive." }
        val iv = archive.copyOfRange(1, 1 + IV_BYTES)
        return Cipher.getInstance("AES/GCM/NoPadding").apply { init(Cipher.DECRYPT_MODE, key, GCMParameterSpec(128, iv)) }.doFinal(archive.copyOfRange(1 + IV_BYTES, archive.size))
    }
    fun sha256(bytes: ByteArray): String = MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }
    fun verify(bytes: ByteArray, checksum: String) = sha256(bytes).equals(checksum, ignoreCase = true)
}
