package com.menstyle.app.security

import org.junit.Assert.assertEquals
import org.junit.Test

class BackupManifestCodecTest {
 @Test fun rejectsTraversalAndPreservesValidManifest() {
  val bytes=BackupManifestCodec.encode(LocalBackupManifest(createdAt=1,mediaFiles=listOf("shirt.jpg")))
  assertEquals("shirt.jpg",BackupManifestCodec.decode(bytes).mediaFiles.single())
  try { BackupManifestCodec.decode("{\"schemaVersion\":1,\"createdAt\":1,\"mediaFiles\":[\"../x\"]}".toByteArray()); throw AssertionError("expected rejection") } catch (_: IllegalArgumentException) {}
 }
}
