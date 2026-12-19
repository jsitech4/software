# Requirements and acceptance

MenStyle is a men-only, offline-first native Android app for professional and smart-creative outfit planning. The master prompt defines the complete product requirements. This document operationalizes them as release gates.

1. Local catalogue, wardrobe, rules, plans, care, guides and reminders work without internet or login.
2. Every interactive control performs a persisted or validated action; unavailable integrations show an explicit offline/fallback state.
3. The catalogue contains at least 100 complete, validated men’s looks and demonstrates at least 500 distinct valid configurations by garment IDs.
4. The rules engine has versioned hard rejections and explainable soft scoring; professional restrictions never silently relax.
5. User photos remain app-private; backup is encrypted and validates integrity before restore.
6. Builds, unit tests, lint and device tests (when a device exists) must pass before release. See matrix IDs and `TEST_PLAN.md`.
