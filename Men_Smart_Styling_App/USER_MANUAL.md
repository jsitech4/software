# User manual

Open MenStyle, choose Professional or Creative rules, inspect the local catalogue, save an approved look, or plan it for Monday. All planning and reminders operate from data stored on this device.

## Weekly Planner and reminders

1. Save an approved look, then open **Planner**. Select a date and assign a saved outfit, or choose **Auto-plan 7 days** for a styling-rule-approved, rotation-aware plan. Existing manual assignments are preserved.
2. Each planned outfit has its exact local thumbnail and a checklist for shirt, trousers, shoes, belt, and any tie/accessories. Tick items off as you prepare them; use **Replace** or **Remove** to change the plan.
3. Turn on evening preparation and/or morning reminders, set times as minutes after midnight (for example, `1140` is 19:00), select ISO weekdays (`1` Monday through `7` Sunday), and save. On Android 13+, use **Settings → Allow outfit notifications** once to grant notification permission.
4. Add the MenStyle widget through your launcher's widget picker to see today's persisted plan. It shows an honest “No outfit planned today” state when no local schedule exists.

Reminder delivery is intentionally inexact so it works without exact-alarm privileges. Android may delay it during battery-saving modes; changing or deleting a plan cancels/reschedules the associated work.

## Care, wardrobe value and shopping

1. Open **Settings → Open care & analytics**, select a garment, then add Laundry, Iron, Dry clean, or Repair. The garment becomes unavailable immediately and is excluded from owned-wardrobe recommendations until all care tasks are completed.
2. Tap **Record wear today** only when you actually wear the selected clean garment. Cost per wear uses only these stored events and the garment's entered purchase price; skipped plans add no wear event.
3. Save tailoring/alteration records alongside the garment. The screen labels unworn, underused, balanced and high-rotation items from real history.
4. The capsule and missing-essential lists are deterministic local suggestions. Add suggestions to the wishlist, set optional target prices and a budget, then mark purchased items when appropriate.

MenStyle has no live shopping or price feed in this phase. Every price is a user-entered NGN estimate, not a store quote or availability claim.

## Style Me generator

1. Open **Style Me** and select **Catalogue inspiration** or **Only my wardrobe**.
2. Select an occasion and tap **Generate approved outfits**. Every result has passed the active offline styling rules.
3. In wardrobe-only mode, select **Lock** beside a clean garment to style around it. Items marked laundry, repair, unavailable, and similar non-clean states are excluded.
4. Use **Previous** / **Next** to compare ranked alternatives. **Rescue** removes a lock and proposes different compatible alternatives.
5. Use **Save**, **Save favourite**, **Edit**, or **Duplicate** to manage persistent offline generated outfits.
6. **Export & share PNG** opens Android Sharesheet. Catalogue export uses the exact bundled outfit photo; wardrobe-only export uses selected private garment photos and asks for a photo if none is available.

## Getting started, catalogue and wardrobe

MenStyle is offline-first: an account, network connection, location and camera access are never required to start. In **Settings**, choose Professional or Smart Creative styling mode and store favourite/avoided colours, preferred fits and workplace rules. Preferences adjust only soft ranking; they never override a hard styling-rule rejection.

Use **Explore** to browse curated men's outfits. Published results have their own exact original local photo and structured metadata. Save a look before adding it to the planner. The underlying catalogue includes additional structured records that are intentionally not displayed as photographs until each has a matching visual asset.

In **Wardrobe**, add, edit, search, soft-delete and restore garments. Enter category, colour, fabric, pattern, size, fit, condition and availability. The colour palette provides a visible swatch. **Choose photo** uses Android Photo Picker and **Take photo** uses the device camera; imported pictures are bounded in size and stored in MenStyle's private app storage. Possible duplicates are warnings only and never merge or delete an item automatically. Measurements and tailoring notes remain local.

## Weather, events, travel and dressing guides

Open **Settings → Weather, events & travel** to save manual conditions without location access, add local event dress codes and create a coordinated offline packing list. When you next generate outfits, the latest saved manual weather is shown as a filter and unsuitable fabric/layer candidates are excluded. MenStyle does not claim live weather or calendar data unless the app owner has configured and consented to an optional provider.

Open **Settings → Dressing guides** for original illustrated tie instructions plus suit, shirt, footwear, accessory, pattern, fabric and grooming guidance. Post-wear comfort, fit, confidence and satisfaction feedback is entered in **Care & analytics** and stays on the device.

## Photo assessment

Choose **Settings → Assess a clothing photo**. Select a photo or camera preview to calculate the visible dominant colour locally. The confidence and foreground coverage are calculated from actual pixels; near-white plain background pixels may be excluded. This build has no garment-recognition model, so category, fabric, fit, hidden layers and occasion must be confirmed manually before relying on a styling outcome. No assessment photo is uploaded or retained by this screen.

## Backup, privacy and deletion

Choose **Settings → Backup & privacy** to export an encrypted `.msb` archive of MenStyle records and private photos. Use a passphrase of at least 12 characters; it is not stored and cannot be recovered. Import verifies the archive before it can be staged; **Apply & restart** is a separate confirmation that replaces local MenStyle data.

**Delete local data** requires a second confirmation and permanently removes MenStyle's database, app-private photos and local backup material from the device. Optional cloud sync and cloud vision are unavailable in this build: no account, credentials or personal data is transmitted.
