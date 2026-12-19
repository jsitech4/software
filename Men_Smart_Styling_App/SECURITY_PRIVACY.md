# Security and privacy

Core data is local and no account is required. Photos use app-private storage; no camera, location, calendar or notification permission is requested until the related user action. Android Keystore protects device-local backup keys. No secrets are committed. Users can delete local data and reset learned preferences.

## Local backup and deletion

The Backup & privacy screen exports a versioned `.msb` archive containing the Room database and app-private wardrobe photos. Archives use PBKDF2-HMAC-SHA-256 (210,000 iterations) to derive a 256-bit AES-GCM key from a user-entered passphrase. The passphrase must be at least 12 characters, is not stored by the app, and cannot be recovered by MenStyle. The archive manifest carries SHA-256 checksums for the database and every photo. Import verifies authenticated encryption, manifest/version, checksums, duplicate entries and path traversal before staging; it does not alter existing data until the user explicitly applies the verified restore.

Local data deletion requires a second confirmation and deletes MenStyle's Room database, app-private photos, staged restores and local backup material. Android Auto Backup is disabled so unencrypted app data is not silently included in platform backups.

## Photo assessment privacy

Phase 13 colour assessment samples selected pixels on-device. The temporary photo chosen for assessment is not retained by the assessment screen and no network request is made. No maintained on-device garment-classification model or cloud vision provider ships in this build, so the app never claims an inferred category or uploads an image. A future cloud provider must require a separately recorded upload consent before receiving bytes.

## Optional cloud-backup setup

Local-only encrypted backup is the default. Google Drive is presented only as an optional setup choice and remains disabled until the app owner configures a Google Cloud OAuth client and Drive API. When configured, Android account selection must let the user choose the Google account and grant consent before an encrypted archive is uploaded. Raw wardrobe records, photographs, measurements and location data must never be sent without that explicit consent.
