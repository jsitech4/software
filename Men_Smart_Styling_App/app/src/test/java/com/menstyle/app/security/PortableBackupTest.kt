package com.menstyle.app.security

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Test

class PortableBackupTest {
    private val passphrase = "correct horse battery staple".toCharArray()

    @Test fun roundTripPreservesDatabaseAndPrivateMedia() {
        val archive = PortableBackup.create("database".encodeToByteArray(), mapOf("shirt.jpg" to byteArrayOf(1, 2, 3)), passphrase.copyOf(), now = 10)
        val restored = PortableBackup.open(archive, passphrase.copyOf())
        assertArrayEquals("database".encodeToByteArray(), restored.database)
        assertArrayEquals(byteArrayOf(1, 2, 3), restored.media.getValue("shirt.jpg"))
        assertEquals(10, restored.manifest.createdAt)
    }

    @Test fun rejectsWrongPassphraseTamperingAndUnsafeMediaNames() {
        val archive = PortableBackup.create(byteArrayOf(7), emptyMap(), passphrase.copyOf())
        assertFails { PortableBackup.open(archive, "another secure passphrase".toCharArray()) }
        assertFails { PortableBackup.open(archive.copyOf().also { it[it.lastIndex] = (it.last() + 1).toByte() }, passphrase.copyOf()) }
        assertFails { PortableBackup.create(byteArrayOf(7), mapOf("../private.jpg" to byteArrayOf(1)), passphrase.copyOf()) }
    }

    private fun assertFails(block: () -> Unit) {
        try { block(); throw AssertionError("Expected validation failure") } catch (_: IllegalArgumentException) { }
    }
}
