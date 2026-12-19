# Architecture

The current `:app` module is deliberately compact and buildable. It contains presentation (`ui`), deterministic domain (`domain`), persistence/integrations (`data`), encrypted backup (`security`), local photo analysis (`vision`), reminders and widget support with unidirectional Flow state. It remains suitable for Android Studio maintenance; split into `core:*` and `feature:*` Gradle modules only when ownership or build time makes that worthwhile.

Room/local media are authoritative. Repositories expose Flows; ViewModels transform them into immutable UI state. Optional sync writes a durable journal and never blocks local writes. Deterministic rule evaluation is pure Kotlin and receives explicit versioned data. See `DATABASE_ARCHITECTURE.md`, `STYLING_ENGINE_RULES.md` and `DEVELOPER_GUIDE.md` for release-handover detail.
