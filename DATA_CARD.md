# Data card — TwinSight v0.3

## What this is

240 counterfactual screenshot pairs (480 images) for evaluating whether a vision
language model reads *state* from a UI, rather than guessing from what UIs usually
look like. Each pair is the same page rendered twice with exactly one semantic
property flipped, and the correct answer is guaranteed to change.

Every image is synthetic. No customer data, no scraped screenshots, no personal
information, no real product UI.

## Construction

- Rendered with Playwright 1.65.3 / Chromium at 1280x720, `device_scale_factor=1`.
- One bundled font (Liberation Sans, SIL OFL 1.1) embedded as a `file://` face, so
  no system font substitution can occur. Pages load from `file://` with every
  HTTP(S) route aborted; each page is asserted to make zero network requests.
- Eight properties x 30 pairs: `affordance_state`, `modal_occlusion`,
  `duplicate_label`, `scroll_dependence`, `density_counting`, `focus_state`,
  `selection_state`, `label_swap`.
- Ground truth is derived twice, by independent code paths: once from measured DOM
  geometry and computed style, once from the spec alone. A pair ships only if both
  agree, the twin's answer differs from the base's, and no answer is degenerate.
- `dataset.json` carries a sha256 digest over the task rows and every PNG.

## Known limitations

- One viewport, one locale, LTR only. Mobile, high-DPI and i18n are not covered, and
  `device_scale_factor` must stay 1 or CSS-pixel boxes stop matching image pixels.
- Four synthetic archetypes, not real products. Coverage of real-world UI variety is
  therefore limited by construction.
- At 30 pairs per property a Wilson interval is roughly ±11pp at the extremes and
  ±18pp at 50%. Do not read differences smaller than that as signal.
- Text-dependent properties: `label_swap` and `density_counting` are answerable from
  readable text alone. The OCR control scores 100% on both, which is why they are
  classified as text-variant rather than text-blind.
- The accessibility tree is authoritative for state but carries no geometry, so the
  a11y control refuses occlusion and clipping by design.

## Validation status

Reproduce all of it offline with one command, no key:
`python -m twinsight all --pairs 30 --synthetic blind --run-name demo` (writes
`reports/demo/`, labelled synthetic).

- Eight automated gates pass: determinism (byte-identical re-render), zero network,
  perceptual separation, and five injected-defect mutants.
- All three control arms hit their pre-registered fingerprints: blank canvas 0% pair
  accuracy; OCR-only 0% on state properties and 100% on the two text-variant ones;
  accessibility-tree 100% on the five state properties and an explicit `unable` on
  the three geometry properties, which the tree cannot answer.
- **Human audit: not yet performed.** The harness exists (`twinsight audit sample`,
  then `twinsight audit score`) and gates on `clean_render_rate >= 0.9875` and
  human-versus-oracle agreement, but no sheets have been returned. Treat label
  validity as machine-verified only.

## Intended use

Evaluating and regression-testing UI agents and GUI-grounding models. Not suitable as
a training corpus without checking for leakage, and not a substitute for
task-success evaluation on a live application.

## Licence

Apache-2.0. Bundled font under SIL OFL 1.1 — see `NOTICE`.
