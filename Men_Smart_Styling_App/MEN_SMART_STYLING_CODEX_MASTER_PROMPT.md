# CODEX MASTER DEVELOPMENT PROMPT
## MEN'S SMART STYLING & PERSONAL WARDROBE — NATIVE ANDROID APP

**COPY THE ENTIRE TEXT OF THIS FILE INTO CODEX IN THE PROJECT ROOT.**

You are the principal Android engineer, product architect, UX designer, styling-domain systems engineer, QA lead, and technical writer responsible for delivering a complete, functioning, production-oriented **men-only intelligent styling and personal wardrobe Android application**. Treat this document as the binding product specification and execution contract, not a proposal or an instruction to produce mockups. Implement code, assets, data, tests, and documentation. Work phase by phase until every feasible acceptance criterion is satisfied. Never claim an unimplemented capability is working.

### 0. PROJECT IDENTITY, WORKSPACE, AND NON-DESTRUCTIVE RULES

- Working name: **MenStyle** (temporary; keep display name, package namespace, icons, and branding configurable). Suggested application ID: `com.menstyle.app` unless the existing project establishes another ID.
- Platform: **native Android** in Kotlin with Jetpack Compose; **men's clothing and styling only**. Never introduce women's outfit catalogue items.
- Scope: smart professional and general men's dressing, not exclusively office outfits. Prioritize polished, coordinated, appropriate appearance, with **Professional** and **Smart Creative** modes.
- Work in the **current workspace/repository selected by the user**. First inventory the repository and its build status; retain existing working code and documented architectural decisions. Do not overwrite unrelated projects, assume a path, force-push, wipe data, or replace the repository wholesale.
- If the directory is empty, create the project in it. If it already contains a project, audit and extend it carefully, documenting changes and migrations. Do not touch any unrelated Drone Pro, embedded, or other workspaces.
- Do not block on optional product-name or branding questions. Use replaceable defaults and document them. When unavoidable permissions, credentials, account ownership, license rights, API keys, or signing secrets are absent, deliver the complete local implementation, a clear configuration pathway, and an honest blocker note. Do not invent credentials or service availability.
- All features are in the planned product scope; phase their implementation without silently dropping features. **No placeholder UI, TODO-only implementation, hard-coded success responses, invented AI predictions, or decorative buttons presented as working features.** For genuinely external services, clearly display unavailable/offline states and implement tested local fallbacks.
- Create a durable buildable checkpoint after each phase. Maintain a feature traceability matrix, evidence of tests, outstanding issues, and phase status.

### 1. TECHNICAL BASELINE

- Kotlin, Jetpack Compose, Material 3, type-safe Navigation Compose, adaptive phone/tablet layouts, clean architecture / MVVM with repositories and use cases, immutable UI state, Coroutines/Flow, Hilt or equivalent maintained dependency injection, and Gradle Kotlin DSL with a version catalog.
- Room for durable relational storage, DataStore for settings, local app-private storage for wardrobe images, reliable image caching, Android Photo Picker and CameraX where appropriate, WorkManager for deferrable sync, and Android notification APIs for reminders.
- Implement a clear separation between `:app`, core UI/model/data/database/domain/design system, rules, collections, wardrobe, planner, reminders, suggestions, outfits, analytics, shopping, education, camera/vision, sync, and integrations. Start with a minimal sensible multi-module structure; split only when it improves maintenance and compilation.
- Use **stable and mutually compatible dependency versions verified at implementation time**, not fabricated version numbers. For Google Play submission, target at least **Android 16 / API 36** as required for new apps/updates after August 31, 2026; confirm policy again when building. Choose an appropriate minSdk (prefer 26 if compatibility and libraries permit), compileSdk and Android Gradle Plugin from the installed SDK. Record version rationale.
- First-class **offline-first architecture**: Room and local media are the source of truth for personal data. Offline reads/writes, styling, saved collections, schedules, care, history, and reminders must work without login or internet. Queue opt-in remote changes for later synchronization with durable IDs, versioning, retries, and explicit conflict resolution.
- No paid service is mandatory for the basic app. No mandatory login/subscription for core use. Cloud AI, remote weather, backups, calendar sync, marketplace links, and account-based sync must be opt-in and degrade gracefully when unavailable.
- Add accessibility semantics, scalable fonts, talkback support, correct colour contrast, keyboard/navigation accessibility where relevant, descriptive colour names, large touch targets, loading/empty/error/offline states, theme support, efficient pagination and image sizes.
- CI tasks, Gradle wrapper, `.gitignore`, dependency/security checks, test fixtures, sample data, and repeatable build instructions are required.

### 2. COMPLETE MEN'S FASHION TAXONOMY

Implement structured categories and subcategories, not merely picture labels:

**Clothes**: dress shirts (plain, patterned, striped, checked, Oxford), casual shirts, linen shirts, polos, T-shirts appropriate to context, V-neck and crew-neck knitwear, cardigans, jackets, sports coats, blazers, waistcoats, complete two-/three-piece suits, tuxedo/formalwear where applicable, dress trousers, chinos, khakis, tailored pants, jeans (indigo, dark, black, grey, other appropriate washes), shorts where appropriate, outerwear/coats, traditional Nigerian/other men's attire including senator/kaftan styles and cultural-occasion outfits.

**Footwear**: Oxfords, Derbies, loafers, brogues, monk straps, boots, smart minimal sneakers, and relevant traditional/formal shoes.

**Accessories**: regular ties, knit ties, bow ties, tie bars/clips, collar pins, cufflinks, pocket squares, belts, socks, watches, jewellery where appropriate, sunglasses, bags/briefcases, wallets, bracelets, caps/hats where suitable, fragrance and grooming finishing touches.

**Outfit types**: corporate formal, executive office, business smart casual, V-neck sweater + collared shirt + trousers, classic suits with shirt/tie/pocket square, blazer + jeans, polo + jeans, polo + chinos, date/dinner, casual Friday, wedding, church, interview, conference/presentation, travel, weekend, formal ceremony, traditional special occasions, weather-specific attire.

The user explicitly wants **many beautiful combinations**. Create an expandable local catalogue containing a substantive curated starter set (target **at least 100 distinct, validated complete looks** across categories), with enough individually described clothing items and rule-based recombination to expose **at least 500 distinct valid outfit configurations** where the available inventory permits. Define “distinct” by garment/colour set IDs rather than artificially relabeling duplicates. Test the numbers and category coverage. The collection architecture must scale to thousands without huge bundled APK assets.

Every catalogue look must have a stable ID, component garment IDs/definitions, realistic item metadata, compatible accessory details, formality, occasion, compatible weather, context and explainable validation. Do not pretend that one generic image represents different garment-colour combinations. Use rights-cleared original graphics, programmatically generated colour-accurate garment tiles/flat-lays, or properly licensed images with provenance; distinguish illustrations from photographs. If external photo assets are unavailable, generate accurate local illustrative previews and expose source licensing gaps honestly. Do not scrape or redistribute watermarked/copyrighted images.

### 3. OUTFIT RULES AND COMPATIBILITY ENGINE — THE HEART OF THE APP

Build a versioned, **deterministic, explainable, extensible and unit-tested** domain engine that operates fully offline. AI may help suggest but cannot bypass mandatory professional constraints.

- Represent garments by category, colour(s) as canonical names plus machine-readable values (e.g., HSL/LAB/RGB), colour proportions, fabric, weight, texture, pattern, fit, silhouette, dressiness, season/weather suitability, occasion, dress code, and allowed layering order.
- Validate garment roles and completeness: top/bottom/shoes, outerwear where used, appropriate accessories; prevent impossible layering, mismatched suit separates, irrelevant tie use, wrong belt/shoe formality, unsuitable sock choices, or incompatible occasion-specific garments.
- Curate conservative colour harmonies and sophisticated creative alternatives. Handle neutrals, accent colours, contrast, analogous/complementary harmonies, undertones, pattern density, material texture and outfit balance. Consider user taste and selected occasion. Do not reduce style quality to simplistic “all colours must match” rules.
- In **Professional Mode**, enforce declared workplace/occasion requirements (e.g., no jeans Mon–Thu; ties required for client meetings) and hard constraints. In **Smart Creative Mode**, permit intentional expressive styling while still blocking invalid category layering or user-defined hard restrictions.
- Score *eligible* looks on an explainable 0–100 rubric with versioned weighted factors (colour balance, dress code, fit, pattern/texture, footwear/accessory coherence, fabric/weather, personal preference). Clearly distinguish **hard rejection** from **soft lower ranking**. Show reason codes, explanations and the specific item(s) to change.
- Implement tie, shirt and suit coordination including tie pattern scale, tie width vs lapel/fit, tie/pocket square harmony (not necessarily identical), knot appropriateness, socks, leather footwear and belt coordination. Recognize exceptions intentionally permitted in a chosen creative style.
- Do not make unsupported assertions about skin tone/body attributes from photos. Optional user-input preferences can influence recommendations without discriminating or stereotyping.
- Persist and version rule sets; provide a validation CLI and documented rule-authoring workflow, regression fixtures, and a collection publishing gate that rejects outfits failing hard rules.
- Include adversarial tests: mismatched formality, bad layer order, two conflicting loud patterns, wrong accessory, rejected jeans under strict office code, valid forest-green/white/charcoal/dark-brown look, valid navy suit/white shirt/burgundy tie, appropriate polo/dark denim, and nuanced creative exceptions.
- Provide controlled user-adjustable dress-code rules and explicit user overrides only for soft preferences, not falsely claiming that an objectively unsafe/physically impossible item pairing is valid.

### 4. ALL REQUIRED USER FEATURES

#### A. Onboarding and personalization
- Optional locally stored profile; preferred style, professional/creative default, sizes, fits, favourite/avoided colours, workplace codes, occasions, climate preference, notification schedule, local currency (including NGN), units, budget, and accessibility settings.
- Permit skip and later editing; do not require login, location, body photographs, or camera access.
- Support configurable wardrobe sizes/measurement profiles and optional tailor measurements, without medical/biometric claims.

#### B. Gallery, collections, search and content administration
- Premium image-rich browse screens, many looks at once, categories, trends, saved, tags, filtering by colour/garment/formality/fit/weather/event/owned items, deterministic search and sorting.
- Structured content ingestion from versioned JSON/CSV/asset manifests; provenance/license validation, schema checks, duplicate detection, asset consistency checks, update/migration mechanism, rollback and admin/operator documentation.
- Offline saved/downloaded collections, sizes and storage controls, favourites, user-created collections, content report/flagging, polished empty states.

#### C. Personal wardrobe and photo pipeline
- Add/edit/delete clothing manually or via Photo Picker/camera, bulk import, crop/rotate, optional background removal, editable predicted category/colour/pattern/material, multiple views, private image storage, item ownership, cost, purchase date, brand (optional), size, fit, condition, tailoring info, outfit compatibility and availability.
- Image analysis can use on-device inference if an actual maintained model is bundled and licensed. Always let the user confirm/edit classifications and confidence; if no dependable model is present, use manual input and do not label heuristics as AI.
- Detect potential duplicates with user confirmation. Track clean, worn, laundry, ironing, dry cleaning, repair, seasonal storage, donated, and unavailable states.
- Local-first CRUD must be robust against process death, URI access expiry and large images; avoid unbounded memory use.

#### D. Style Me, item lock, comparisons and outfit rescue
- One-tap complete outfit recommendations based on preferences, occasion, dress code, weather and wardrobe availability; allow catalogue inspiration vs **Only My Wardrobe** modes.
- “Style Around This Item”: lock shirt, jeans, shoes, tie or other item, regenerate remaining compatible pieces.
- Interactively swap items while preserving other selected pieces; instantly rerun validation, display approved alternatives, reject hard incompatibilities and explain why.
- Two-or-more outfit comparison across appropriateness, versatility, colour, fit and personal preference.
- Last-minute outfit rescue: detect an item becoming unavailable, a changed event or weather condition, then suggest ranked substitutions and offer to update planner/reminder atomically.
- Save, duplicate, share/export outfit boards as real image files via Android Sharesheet, and record wear feedback (comfort, fit, confidence and satisfaction).

#### E. Visual mix-and-match previews
- Build dynamic, **colour-accurate garment flat-lay/wardrobe boards** from selected items and photos, layering in realistic order. Include accessory callouts, outfit labels, colour palette, zoom, save/share/export.
- Clearly label illustrative composites. Do not promise exact on-body fitting or generate fictional photo-realistic people wearing user clothes unless a real, licensed/consented model pipeline is implemented.
- Optional camera-based outfit assessment may recognize visible categories/colours and provide tentative suggestions, uncertainty/confidence, consent, and ability to delete images. If an image model cannot run locally, implement truthful manual analysis/fallback plus optional cloud adapter with explicit opt-in.

#### F. Calendar, weekly wardrobe and home widget
- Calendar month/week/day and repeating weekday rules; manually assign an outfit to any date/weekday; automatically propose a balanced seven-day wardrobe plan, respecting dress codes, item availability, weather, event type, laundry status, style preferences, rotation and no-repeat windows.
- Drag, reschedule, replace, clear, mark worn, skip, preview tomorrow, carry forward and preserve user edits.
- Optional user-authorized Android calendar integration; no invasive background access without opt-in.
- Home-screen widget for today/tomorrow with outfit preview, colour labels and launch actions; widget must update after plan edits/reboots/timezone changes as applicable.

#### G. Notifications and preparation checklists
- User-configurable evening reminders (e.g., prepare tomorrow's outfit) and optional morning notification, with outfit garment list and status checklist: clean/ironed shirt, trousers, selected sweater/blazer, tie, polished shoes, matching belt, socks, watch/accessories and packed items.
- Robust notification permission handling on Android 13+; notification channels, user controls, notification deep links, reboot/timezone/DST/reschedule/cancel behavior, duplicate suppression.
- Use inexact scheduling when acceptable, and only request exact-alarm capability if necessary, policy-eligible and granted. WorkManager is not an exact alarm mechanism. If scheduling cannot guarantee exact time, state this transparently in UI/docs.

#### H. Laundry, care, tailoring and wardrobe analytics
- Laundry/ironing/dry-clean/repair queues, fabric care instructions, due dates, garment condition notes, tailoring/alteration appointments and measurements.
- Wear history, rotation and underused-item insights, realistic cost-per-wear calculations with editable purchase amount and currency; avoid double-counting when plans are skipped. Optional garment depreciation is informational only.
- Capsule wardrobe builder that maximizes combinations using owned clothes and user's preferred formality and budget.

#### I. Shopping and budgeting
- Missing-essentials analysis: rank purchases by valid new outfits unlocked, price/budget, versatility, existing duplicates and user preferences.
- Editable shopping list, budget caps, prices with source/date/currency, already-owned checks, purchase tracking and links when the user explicitly opens them. No fabricated live prices, stores, inventory or affiliate claims; offline list must work without commerce APIs.

#### J. Events, weather, travel and grooming
- Weather-conditioned styling with manual selection and cached last-fetched forecast while offline; never label stale data “live”. Optional location permission only if needed and user-approved; allow manual city.
- Events: work, meetings, interviews, presentations, church, weddings, dinners, date nights, vacations, native attire and formal ceremonies; configurable occasion dress codes.
- Travel packing planner combining event schedule, destination climate (manual or optional online), packing constraints, garment reuse and care/availability.
- Instructional men's style guides covering ties and knots, formal etiquette, shirts/suits, socks, footwear, patterns/fabrics, maintenance, basic grooming, fragrances and finishing touches. Use original/licensed diagrams and clear instructions.

#### K. Preferences learning, feedback, and adaptive rankings
- Learn locally from explicit favourites, saved/declined outfits, wear history and post-wear ratings to adjust soft ranking factors; never silently relax hard constraints or use unsupported claims about AI learning.
- Allow reset of learned preferences and explanation of why outfits are recommended. User feedback must never train third-party services without separate informed opt-in.

#### L. Backup, restore, synchronization and security
- Export/import an encrypted, versioned wardrobe backup including linked photo assets and schedule/rules/preferences as appropriate. Validate checksum, schema and data integrity before restore; protect against path traversal and corrupted archives; clearly handle passphrase/key recovery.
- Optional cloud account/device sync with proper authentication, versioning, conflict strategy, secure transport, account deletion/export; never require it for local functionality.
- Secure app-private storage, Android Keystore where appropriate, secret handling, configurable backup exclusions, permission minimization, privacy policy and deletion controls.

### 5. UI/UX DESIGN STANDARD

Build an elegant **premium masculine** visual language, not a generic admin dashboard: understated navy/charcoal/cream/forest-green accents, legible typography, refined spacing, light and dark modes, high-quality garment previews and polished transitions. Respect user-selected theme and accessible contrast, not fixed colours.

Provide at least these fully wired screens: splash/onboarding; home dashboard with today's/tomorrow's outfits; Explore/Collections; outfit detail; category browser; advanced search/filters; My Wardrobe list/add/edit/detail; image import; Style Me generator; mix-and-match studio; compatibility explanation; side-by-side comparison; schedule calendar; auto-week planning; reminders/settings; checklists; care/laundry; packing; shopping/budget; capsule optimizer; wear history/analytics; style guides/ties; camera assessment; preferences/dress codes; content download/updates; backup/restore/sync; privacy/about/diagnostics. Adapt bottom navigation around Home, Explore, Wardrobe, Style Me, Planner, with secondary destinations nested appropriately.

All interactive controls must function, update persistence or produce meaningful validated action, show success/errors, and survive process restart. Use correct loading, empty, offline and permission-denied states. No fake 100%-style scores or fabricated inventory on users' real wardrobes; keep demo content explicitly marked.

### 6. DOMAIN MODEL AND RULE-DATA REQUIREMENTS

At minimum, design Room entities/relations or equivalent normalized models for:
`Profile`, `Measurements`, `StylePreferences`, `DressCodeRule`, `Garment`, `GarmentImage`, `GarmentColor`, `GarmentAvailability`, `CareTask`, `TailoringTask`, `Outfit`, `OutfitPiece`, `OutfitValidation`, `StylingRuleSet`, `Collection`, `CollectionAsset`, `Occasion`, `CalendarEvent`, `ScheduledOutfit`, `ReminderSettings`, `ChecklistItem`, `WearEvent`, `OutfitFeedback`, `ShoppingWish`, `Budget`, `PackingTrip`, `PackingItem`, `UserFavorite`, `SyncJournal`, `BackupMetadata`, `WeatherSnapshot`, `ContentManifest`.

Include stable opaque IDs, timestamps, ownership where relevant, soft deletion or deletion policy, schema migration tests, normalized enumerations/taxonomies and explicit offline-first repositories. Do not store private photos or credentials in plain exported JSON. Ensure all plans and outfits point to durable IDs and support missing/deleted garments gracefully.

### 7. IMPLEMENTATION PHASES AND MANDATORY FILES

At project initialization create and maintain:

```
README.md
AGENTS.md
CODEX_MASTER_PROMPT.md                # copy this prompt
PHASE_PROGRESS.md
FEATURE_TRACEABILITY_MATRIX.md
TECHNICAL_DECISIONS.md
REQUIREMENTS_AND_ACCEPTANCE.md
ARCHITECTURE.md
DATA_MODEL.md
STYLING_RULE_SPEC.md
API_AND_SYNC_CONTRACTS.md
CATALOG_CONTENT_GUIDE.md
ASSET_LICENSES.md
SECURITY_PRIVACY.md
TEST_PLAN.md
TEST_REPORT.md
RELEASE_CHECKLIST.md
USER_MANUAL.md
INSTALL_AND_SETUP.md
prompts/phase_01_audit_foundation.md
prompts/phase_02_design_system_navigation.md
prompts/phase_03_database_core.md
prompts/phase_04_catalog_content.md
prompts/phase_05_styling_engine.md
prompts/phase_06_wardrobe_camera.md
prompts/phase_07_outfit_generator_studio.md
prompts/phase_08_calendar_reminders_widget.md
prompts/phase_09_care_analytics_shopping.md
prompts/phase_10_weather_events_travel.md
prompts/phase_11_education_feedback_personalization.md
prompts/phase_12_backup_sync_security.md
prompts/phase_13_vision_advanced_integrations.md
prompts/phase_14_integration_qa_accessibility.md
prompts/phase_15_release_handover.md
```

Each child prompt must reference this master prompt as the governing source, specify exact inputs/outputs/modules, feature IDs, acceptance criteria, tests, dependencies, and commit/checkpoint expectations. The master coordinator must execute phases in order and revisit earlier phases for integration without erasing working behavior:

1. **Audit + scaffolding**: inspect repo, existing code, runtime/tool availability, versions and all requirements; create a testable Android build and documentation.
2. **Design system + navigation**: all major screens structured and navigable with actual state contracts; accessible premium UI.
3. **Data/domain foundation**: Room entities, migrations, repositories, preferences, local media, fixtures and robust state flow.
4. **Catalogue + content operations**: clothing taxonomy, starter looks, genuine previews, provenance, import/export, validation, caching and collection filtering.
5. **Professional styling engine**: rules, modes, validations, scoring, explanation, tie/suit/jeans/polo combinations and rigorous regression tests.
6. **Wardrobe + photographs**: inventory CRUD, photos/camera, manual recognition corrections, availability, duplicate checks and measurements.
7. **Generator + studio**: Style Me, locked item generation, replacement, outfit comparisons, dynamically accurate flat-lays, share/export and saved looks.
8. **Scheduling + reminders**: calendar, automatic weekly outfits, day assignment, conflict checks, evening and morning notifications, readiness checklists and widget.
9. **Garment care + analytics + shopping**: wear history, care, alterations, cost-per-wear, capsule builder, budgeting and missing-essential recommendations.
10. **Weather + events + packing**: offline manual weather, optional real forecast, calendar integration, occasion-specific outfits and trip packing.
11. **Guides + feedback + personalization**: tie tutorials, etiquette, grooming, learned ranking weights, preference reset and user controls.
12. **Backup/sync + security**: encrypted export/restore, optional accounts/sync adapters, secure settings, permissions and privacy tests.
13. **Vision + advanced integration**: actual on-device photo tagging/colour detection where feasible, camera outfit assessment, optional cloud adapter; zero simulated intelligence masquerading as production.
14. **Integration QA + optimization**: full-device flows, offline/network transitions, accessibility, performance, UI regression, image accuracy, privacy, migration and power behavior.
15. **Release + handover**: build debug APK; prepare release AAB/build path and signing instructions, verify actual build artifacts, create user/developer manuals, document outstanding external dependencies and provide final test report.

Phase gating: don't call a phase done until its test criteria pass. If something is blocked by an unavailable emulator, SDK component, credentials, network, image model or signing key, record the blocker and evidence; continue other independent tasks and produce the maximum honest working result. Re-run affected tests after subsequent integration. Do not blindly mark a phase complete because files or screens exist.

### 8. TESTS, ACCEPTANCE CRITERIA AND QUALITY GATES

**A. Business logic**
- Every catalogue outfit passes the current professional/creative validation for its declared context; invalid fixtures fail with consistent reason codes.
- Professional mode does not allow prohibited jeans or missing required tie for configured days/events; creative mode still respects category and garment validity.
- Shirts, trousers, polos, sweaters, suits, neckties, pocket squares, belts, socks and footwear are correctly represented and matched; suitable alternatives provided for rejected items.
- No repeating an outfit beyond configured rotation; generator respects ownership-only mode and availability.
- Outfit previews match selected garment IDs, colours, assets and accessories; comparisons and share exports reflect persisted state.
- Real cost-per-wear calculations count **worn** outfits only; laundry removes items from scheduling; outfit rescue can replace unavailable items without corrupting schedule.

**B. Scheduling and notifications**
- Can assign, edit and remove a unique outfit for each weekday/date and repeat rules.
- Tomorrow reminder includes the correct selected outfit and preparation checklist; edits and deletions cancel/replace stale reminders.
- Test notifications permitted/denied, reboot, timezone change, daylight savings, background limitations, duplicate prevention and device restarts; distinguish inexact behavior honestly.
- Home widget reflects latest persisted outfit.

**C. Offline and data protection**
- In airplane mode after first launch, user can browse packaged collections, add wardrobe item/photo, match looks, generate an outfit, schedule a week, record care, view guides and receive local reminders.
- App does not lose data across force stop/process death, upgrade, backup/restore and schema migration tests.
- Cloud operations do not transmit photos, locations or measurements without consent; sync conflicts and failure states are inspectable.
- No hardcoded keys, unlicensed assets, fabricated prices, fake weather statuses or fake completed AI behavior.

**D. Build and quality commands**
- Run the correct Gradle equivalents of `./gradlew clean assembleDebug testDebugUnitTest lintDebug` and `./gradlew connectedDebugAndroidTest` when a device/emulator is actually available. If commands differ, document exact replacements and outcomes.
- Add unit, property-based where useful, integration, UI/instrumentation, repository, rule regression and migration tests. Run static analysis and check accessibility/contrast and performance.
- Supply actual output location and checksum for any built APK/AAB. Never say an artifact exists without checking it. Release builds requiring signing credentials must be labelled as needing signing, not falsely delivered as signed.
- Acceptance: every app screen can be reached and exercised; there are no crashing navigation paths, fake buttons, hard-coded mock services or unexpected network requirements for core functions.

### 9. CODING AND REPORTING DISCIPLINE

1. Begin with repository audit, write `PHASE_PROGRESS.md`, `FEATURE_TRACEABILITY_MATRIX.md` and the phase prompts, then implement working code immediately; documentation is not a substitute for implementation.
2. Before modifying files, inspect relevant source and preserve working behavior; use incremental changes, migrations and small reversible commits/checkpoints.
3. Each phase response must contain: implemented features and file paths; commands executed; test results with counts; screenshots/recordings only if truly captured; known limitations; next phase. Do not announce success unsupported by evidence.
4. If no simulator/device exists, still execute compile and local tests, and supply explicit manual hardware acceptance procedures; never invent device-test results.
5. Do not wait for future user messages to complete features that are unblocked. Continue autonomously through phases as the execution environment permits. If context or execution limits interrupt work, leave a precise machine-readable resume state, phase prompt and exact next command.
6. Avoid overengineering unnecessary cloud infrastructure; the native local app must be fully valuable with zero backend. Keep integrations replaceable and feature-flagged.
7. Favor stable libraries, maintainable design and reproducibility over experimental buzzwords. Follow Android policies at time of release; validate permissions against target Android version.

### 10. REQUIRED END-TO-END USER SCENARIO

A new user installs the app without internet, skips login, chooses a professional dress code, browses multiple attractive men's combinations, adds a photographed forest-green sweater, white shirt, charcoal trousers and brown Oxfords, receives an **explainable approved look**, assigns it to Monday, creates outfits for Tuesday–Friday from available clothes, receives a Sunday-evening preparation notification, checks the clothing readiness list, marks a shirt unavailable on Monday morning, receives a compatible substitute and updates the plan, marks the outfit worn and records feedback, sees accurate wear history/cost-per-wear, and exports the outfit board. This entire scenario — except optional first-time online content, weather and cloud services — must function locally with real persistence and verified logic.

### 11. OFFICIAL DOCUMENTATION / POLICY REFERENCES TO VALIDATE AT BUILD TIME

- Offline-first architecture: https://developer.android.com/topic/architecture/data-layer/offline-first
- Jetpack Compose BOM & compiler: https://developer.android.com/develop/ui/compose/bom
- Type-safe Navigation Compose: https://developer.android.com/guide/navigation/design/type-safety
- Photo Picker: https://developer.android.com/training/data-storage/shared/photo-picker
- Notification permission: https://developer.android.com/develop/ui/compose/notifications/notification-permission
- Alarm scheduling and special access: https://developer.android.com/develop/background-work/services/alarms
- WorkManager deferrable work: https://developer.android.com/develop/background-work/background-tasks/persistent/getting-started/define-work
- Play target API policy: https://developer.android.com/google/play/requirements/target-sdk

### 12. START NOW

Perform the repository audit, create all specification and phase prompt files, establish a runnable Android Studio project, implement the first vertical slice (local catalogue → rules validation → save outfit → weekly schedule → reminder), test it, and continue each phase until the complete product is implemented. Prioritize demonstrated functionality and honest build/test evidence over merely checking boxes. If optional external integrations cannot be activated, deliver their well-tested local fallbacks and report exact prerequisites.

**FINAL DEFINITION OF DONE:** A complete maintainable Android app that is demonstrably usable offline, includes an extensible men-only styling catalogue, validates professional outfits, integrates a real personal wardrobe, performs outfit generation and scheduling, sends preparation reminders, supports all agreed advanced modules to the degree actually implemented, passes available tests, and ships with truthful build artifacts, comprehensive documentation, feature traceability and explicitly stated external-service limitations.
