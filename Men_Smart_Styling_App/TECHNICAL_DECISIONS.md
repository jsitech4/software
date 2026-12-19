# Technical decisions

| Decision | Rationale |
|---|---|
| minSdk 26 / compileSdk & targetSdk 36 | Installed SDK 36, API 36 meets stated 2026 target requirement; API 26 supports modern local features. |
| AGP 8.9.2 / Gradle 8.11.1 / JDK 17 | Compatible stable Kotlin Android toolchain selected for the installed JDK. |
| Compose Material 3 | Native adaptive, accessible UI. |
| Room + DataStore | Durable relational personal data plus settings, both offline. |
| WorkManager for first reminder slice | Durable deferrable request; UI expressly labels timing as inexact. |
