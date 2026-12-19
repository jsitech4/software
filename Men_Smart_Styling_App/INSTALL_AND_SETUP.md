# Install and setup

## Build requirements

- Android Studio with Android SDK Platform 36 and Build Tools 36.0.0.
- JDK 17.
- An Android device or emulator running API 26 or newer.

Open this directory in Android Studio, let Gradle sync, then run the `app` debug configuration. The project uses the Gradle wrapper and does not need a globally installed Gradle version.

From PowerShell:

```powershell
.\gradlew.bat testDebugUnitTest assembleDebug lintDebug
```

Install the verified debug artifact with Android Studio, or with a connected device:

```powershell
adb install -r app\build\outputs\apk\debug\app-debug.apk
```

## First-use setup

1. Open MenStyle. No account, location, camera or network access is required.
2. Choose Professional or Smart Creative mode in **Settings** and optionally save favourite/avoided colours, preferred fits and workplace rules.
3. Browse curated photo-backed looks, or add private wardrobe garments with accurate category, colour, fabric, size, fit and availability.
4. Save a recommendation before assigning it in **Weekly Planner**. Enable notifications only if you want reminder delivery.
5. Use **Settings → Backup & privacy** to create an encrypted portable backup. Choose and retain a passphrase of at least 12 characters; MenStyle cannot recover it.

## Release build and signing

An unsigned AAB can always be built:

```powershell
.\gradlew.bat bundleRelease
```

It is created at `app/build/outputs/bundle/release/app-release.aab`. It is not suitable for Play upload until signed with the app owner's upload key.

Do not put a keystore or credentials in source control. Provide all values either as environment variables or Gradle properties:

```powershell
.\gradlew.bat bundleRelease `
  -PMENSTYLE_RELEASE_STORE_FILE=C:\secure\menstyle-upload.jks `
  -PMENSTYLE_RELEASE_STORE_PASSWORD=<store-password> `
  -PMENSTYLE_RELEASE_KEY_ALIAS=<key-alias> `
  -PMENSTYLE_RELEASE_KEY_PASSWORD=<key-password>
```

The same names can be supplied as environment variables. Verify the signed result before distribution with `jarsigner -verify -certs -verbose app\build\outputs\bundle\release\app-release.aab`. There is no bundled key, account, Play Console configuration or publication evidence.

## Optional integrations

Cloud sync, cloud vision, calendar import and live-weather access are intentionally unconfigured. They remain optional and must be connected by the app owner with an explicit consent flow. See `API_AND_SYNC_CONTRACTS.md` and `SECURITY_PRIVACY.md`.
