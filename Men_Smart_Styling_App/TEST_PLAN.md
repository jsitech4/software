# Test plan

- Unit: rule hard rejects/approvals, scoring, date planning, cost-per-wear, content schemas and backup integrity.
- Repository/integration: Room CRUD/migrations, DataStore, media URI resilience, sync journal and restore.
- UI/instrumentation: navigation, accessibility semantics, notification permission, planner edits and offline restart.
- Manual device: Photo Picker/camera, widget, reboot/timezone/DST and permission denied paths.
- Commands: `gradlew.bat clean assembleDebug testDebugUnitTest lintDebug`; then `connectedDebugAndroidTest` only when an emulator/device is available.
