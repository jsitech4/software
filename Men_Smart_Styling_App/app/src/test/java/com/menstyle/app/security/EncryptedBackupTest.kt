package com.menstyle.app.security

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test
import javax.crypto.KeyGenerator

class EncryptedBackupTest {
    private val key = KeyGenerator.getInstance("AES").apply { init(256) }.generateKey()
    @Test fun encryptedPayloadRoundTripsAndChecksumDetectsTampering() {
        val archive = EncryptedBackup.encrypt("offline wardrobe".toByteArray(), key)
        assertEquals("offline wardrobe", EncryptedBackup.decrypt(archive, key).decodeToString())
        assertFalse(EncryptedBackup.verify(archive + 1, EncryptedBackup.sha256(archive)))
    }
}
