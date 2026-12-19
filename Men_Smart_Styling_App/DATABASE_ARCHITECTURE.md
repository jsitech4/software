# Database architecture and migrations

## Local source of truth

MenStyle uses Room database `menstyle.db` (schema version 8) as the durable source of truth. `DataStore` holds lightweight application settings. Photos are stored only as app-private file paths under `filesDir/wardrobe-images`; external Photo Picker grants are not relied upon after import.

The database separates curated catalogue/saved/scheduled looks from personal garments and normalized supporting records. It includes profiles/preferences, garments/images/colours/availability, measurements, care and tailoring, outfits/pieces/validation/rules, collections/assets/content manifests, events/reminders/checklists, feedback/wear, shopping/budgets, packing, favourites, sync journals, backup metadata and weather snapshots.

Repositories expose `Flow` reads and transact related writes. Planner assignment creates/replaces its preparation checklist atomically. Care availability and generated wardrobe eligibility read persisted local state.

## Migration history

| Version | Change |
|---:|---|
| 1 → 2 | Initial profile, preference, wardrobe, image, care and outfit tables. |
| 2 → 3 | Normalized measurements, dress codes, garment metadata, events, schedules, feedback, shopping, packing, sync, backup and weather tables. |
| 3 → 4 | Catalogue colours, fabric, patterns, accessories, weather, collection and preview provenance. |
| 4 → 5 | Garment fabric/pattern/fit/condition/tailoring/purchase fields. |
| 5 → 6 | Schedule update timestamp and reminder weekday configuration. |
| 6 → 7 | Explicit garment wear events and duplicate-prevention index. |
| 7 → 8 | Preferred-fit style preference. |

Schemas are exported under `app/schemas/com.menstyle.app.data.MenStyleDatabase/`. `MenStyleDatabase` registers every migration; destructive fallback is not enabled.

## Backup/restore compatibility

Portable backup includes a versioned manifest, database bytes and private photo files. It is encrypted before export. Before restore staging, archive authentication, checksums, safe entry names, SQLite `integrity_check` and a supported Room database version are required. Older supported databases are migrated by Room at next startup. A database from a newer unsupported schema is rejected rather than risking data loss.

## Maintenance rules

When changing an entity, increment the Room version, add a tested migration, export the schema, preserve existing columns/data and add a migration test on an installed device/emulator. Never introduce `fallbackToDestructiveMigration` for personal wardrobe data.
