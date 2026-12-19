# Styling engine and configuration

## Design

`StylingEngine` is a versioned pure-Kotlin evaluator (`2.0.0`). It receives explicit `OutfitDefinition`, styling mode and optional dress-code restrictions. It makes no network or AI call. It returns approval, score, score breakdown, stable rule codes, user-facing reasons and alternatives.

Professional mode applies hard business restrictions such as no jeans or sneakers. Smart Creative mode retains objective component/layer restrictions but can downgrade expressive pattern or fit concerns to soft preferences.

## Hard rules

- A complete look needs top, lower garment, footwear and belt.
- A required tie must be present; polo plus tie is rejected.
- Formal looks cannot use polo or T-shirt tops.
- Configured restrictions can prohibit jeans/sneakers, require a tie/jacket, set minimum formality or restrict primary colours.
- Leather shoe and belt colour must coordinate.
- In Professional mode, competing loud shirt/tie patterns are rejected.

## Soft scoring factors

The fixed 0–100 rubric evaluates colour harmony, dress code, garment/layer correctness, pattern/fabric/texture, footwear/accessory coherence and weather/fit. Missing finishing accessories, questionable colour harmony, warm wool in declared hot weather, oversized professional fit and Smart Creative pattern tension lower ranking but do not falsely turn a hard failure into approval.

## Weather and preferences

`WeatherStyling` operates only on saved manual conditions or supplied cached data. In Phase 14, `OutfitGenerator` was connected to use the latest manual condition on generation. Heat excludes warm wool/layers, rain discourages linen, and cool conditions discourage unsupported polo/T-shirt choices. No weather is assumed when the user has not saved one.

Preferences and feedback remain soft inputs. Mandatory validation always runs first, so favourites, preferred fits, ratings or saved looks cannot approve an unsuitable combination.

## Authoring and regression workflow

1. Add a fully specified `CatalogueOutfitEntity` in `CatalogueContent` with stable ID, components, colours, fabric, pattern, occasion, weather, collection and provenance.
2. Add an exact visual asset before publishing a photographic record. Do not reuse a similar photograph for a different combination.
3. Run `CatalogueContentTest`, `CatalogueStylingRegressionTest`, `StylingEngineTest` and `OutfitGeneratorTest`.
4. A record failing a hard rule must be corrected or withheld; do not override a hard result through a user preference.

The regression suite includes suit/shirt/tie approval, strict-jeans rejection, belt/shoe mismatch, polo/tie conflict, pattern handling, restrictions, deterministic generation and weather filtering.
