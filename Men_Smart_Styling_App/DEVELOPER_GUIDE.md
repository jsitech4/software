# Developer guide

## Project structure

The initial Android module intentionally keeps cohesive packages while preserving clear boundaries:

- `ui`: Compose screens, ViewModel, design visuals and sharing.
- `domain`: deterministic styling, generation, planning, weather, analytics and validation.
- `data`: Room entities, DAOs, repositories, catalogue content, DataStore and optional-provider contracts.
- `security`: encrypted backup/restore and Android Keystore boundaries.
- `vision`: local pixel colour analysis and optional cloud adapter contract.
- `reminders` and `widget`: WorkManager-backed reminders, rescheduling receiver and home-screen widget.

`MenStyleViewModel` combines repository `Flow`s into immutable `MenStyleUiState`. The core user flows do not wait for optional remote services.

## Build and test

```powershell
.\gradlew.bat clean testDebugUnitTest lintDebug assembleDebug assembleDebugAndroidTest bundleRelease
adb -s emulator-5554 install -r app\build\outputs\apk\debug\app-debug.apk
adb -s emulator-5554 install -r app\build\outputs\apk\androidTest\debug\app-debug-androidTest.apk
adb -s emulator-5554 shell am instrument -w com.menstyle.app.test/androidx.test.runner.AndroidJUnitRunner
```

The host test suite covers styling regressions, catalogue integrity, generation, planning, care/analytics, weather, reminders, backup format and local vision. Instrumentation covers navigation, private wardrobe persistence, planner/checklist/reminder persistence and widget-provider registration.

## Content and assets

Use `CATALOG_CONTENT_GUIDE.md` and `ASSET_LICENSES.md`. Catalogue images must be original or properly licensed, mapped only to the exact outfit ID, with no watermark, logo or visually similar substitution. Do not publish unphotographed records as photographs.

## Security and optional integrations

Do not commit keystores, `signing.properties`, passwords, OAuth client secrets or tokens. See `INSTALL_AND_SETUP.md` for the release-signing contract. `API_AND_SYNC_CONTRACTS.md` documents optional sync and vision adapters. Providers must add explicit consent, secure credential handling, error states and offline fallbacks before network transmission.

## Routine maintenance

Keep Android/Gradle dependency upgrades deliberate and rerun the complete build/test matrix. Review lint, schema migrations, backup compatibility and asset provenance with every release. Re-test notification timing, Photo Picker/camera, widget hosting, Storage Access Framework restore and airplane mode on at least one real device before production distribution.
