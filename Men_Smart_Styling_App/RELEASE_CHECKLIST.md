# Release checklist

- [x] Final traceability audit completed; external blockers and known gaps are recorded in `FINAL_HANDOVER_REPORT.md`.
- [x] `clean testDebugUnitTest lintDebug assembleDebug assembleDebugAndroidTest bundleRelease` passed on 2026-11-18.
- [x] Pixel_8 AndroidJUnitRunner suite passed 18/18; the same suite passed 18/18 with emulator airplane mode enabled.
- [x] Debug APK, Android-test APK and unsigned release AAB were inspected and SHA-256 checksummed.
- [x] Source handover archive was created and verified to exclude signing material and generated build/cache files.
- [x] Release signing accepts only ignored Gradle properties/environment variables; no key or credential is in source control.
- [x] Privacy, permissions, asset provenance, installation instructions, user manual, database/rules/developer/API documentation and final report were reviewed/updated.
- [ ] App owner supplies upload keystore/credentials and verifies a signed release AAB.
- [ ] Manual production acceptance: external Photo Picker/camera, notification delivery, launcher widget hosting, Storage Access Framework restore and upgrade from a historical installed database.
- [ ] Play Console configuration, privacy-policy URL, store listing, data-safety declaration and publication approval.
