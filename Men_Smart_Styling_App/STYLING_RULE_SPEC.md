# Styling rule specification

## Rule set 2.0.0

The styling engine is a versioned, deterministic, offline rule evaluator. It
uses only declared garment and dress-code metadata. It has no model training,
remote dependency, fabricated prediction, or implied probability.

StylingRequest combines an OutfitDefinition, either Professional or Smart
Creative mode, and optional DressCodeRestrictions. A result contains its
approval state, a 0-100 rubric score, coded evaluations, alternatives, and the
score breakdown. A zero score means one or more hard violations blocked the
look; it is not a prediction of style quality.

## Hard rules

Hard rules block the look and identify a replacement action:

- CORE_COMPONENTS / FINISHING_COMPONENTS: top, lower garment, shoes, and belt
  must be declared.
- TIE_REQUIRED: applies to a declared tie requirement, or Professional client
  meeting and boardroom contexts.
- POLO_TIE_CONFLICT and FORMAL_TOP_CONFLICT: prevent a tie with a polo and a
  polo/T-shirt in a formal outfit.
- JEANS_PROHIBITED, SNEAKERS_PROHIBITED, JACKET_REQUIRED,
  FORMALITY_TOO_LOW, and COLOUR_RESTRICTED: enforce local workplace,
  occasion, or user-configured restrictions.
- BELT_SHOE_MISMATCH: black leather footwear requires a black belt; brown/tan
  leather footwear requires a brown/tan belt. This intentionally does not
  impose a leather-belt rule on sneakers.
- COMPETING_PATTERNS: two statement patterns are prohibited in Professional
  mode. The same combination is only a stated preference in Smart Creative.

## Soft preferences and scoring

Soft evaluations do not block a look. They make subjectivity visible:
unstructured professional layers, oversized professional fit, hot-weather wool,
missing finishing accessory, uncertain colour harmony, and Smart Creative
competing patterns.

The disclosed score has fixed maximums: colour harmony 20, dress code 25,
garment/layer 18, pattern/texture/fabric 12, footwear/accessories 12, and
weather/fit 13. Each soft preference has a small documented deduction. The
breakdown is returned with every result so callers never treat it as an opaque
compatibility prediction.

## Catalogue policy and regression gate

Published catalogue looks carry component, colour, fabric, pattern, accessory,
weather, collection, and occasion data. Formal, office, and occasion entries
are checked in strict Professional context; casual, smart-casual, and
traditional entries are checked in Smart Creative context. The regression test
requires every declared look to pass that context. The catalogue generator
normalises casual sneaker/denim variants before publishing a formal, office, or
occasion look.

## Extensibility

DressCodeRestrictions is intentionally serializable by a future repository
layer: it supports jeans, sneakers, jacket, tie, minimum-formality, and allowed
primary-colour policies. New rules require a stable code, severity, explanation,
alternative, and tests before the rule-set version is advanced.
