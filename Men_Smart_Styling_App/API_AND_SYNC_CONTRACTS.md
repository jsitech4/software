# API and sync contracts

There is no mandatory backend. Optional adapters expose explicit `Unavailable`, `Queued`, `Synced`, `Conflict` and `Failed` states. Sync journal entries carry opaque entity ID, entity type, version, operation, timestamp and content hash. `SyncCoordinator` persists these outcomes and will not apply last-write-wins: a conflict remains pending until the user explicitly chooses local or remote handling. The shipped provider is `UnconfiguredSyncProvider`, which makes no network request.

There is also an `OptionalVisionProvider` contract. The shipped `UnconfiguredVisionProvider` returns an explicit unavailable/consent-required outcome and never sends image bytes. An app owner adding a provider must supply their own endpoint, credential storage, account chooser and a per-upload consent flow; no credential, endpoint or account identity is bundled. Weather and calendar adapters require opt-in; stale weather is labelled with its cached timestamp.
