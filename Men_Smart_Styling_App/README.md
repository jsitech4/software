# MenStyle

Offline-first native Android wardrobe and men’s styling application. The governing specification is [CODEX_MASTER_PROMPT.md](CODEX_MASTER_PROMPT.md).

## Status

Phase 1 is in progress. The current vertical slice persists a curated catalogue, applies deterministic professional rules, saves looks, schedules Monday outfits and creates a local preparation notification work request.

## Build

Requirements: JDK 17, Android SDK Platform 36 and Build Tools 36.0.0. On Windows run `gradlew.bat testDebugUnitTest assembleDebug`. APK output, after a successful build: `app/build/outputs/apk/debug/app-debug.apk`.

No account, network, location or cloud service is necessary for current core functions.
