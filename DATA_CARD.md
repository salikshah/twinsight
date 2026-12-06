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
- The text layer given to text-only controls is visibility-filtered (rows and
  actions below a visibility threshold are excluded, by the same rule the DOM
  truth path uses). Absence from that layer is therefore also informative for
  `scroll_dependence` (the clipped button is absent) and dialog buttons appear
  in the layer only when the dialog is open (`modal_occlusion`). The shipped
  OCR control deliberately refuses those two properties, so its fingerprint is
  by construction there; readers should treat those two properties as
  pixel-decided for vision models, with the text-layer caveat stated here.
- Different `--seed` values produce overlapping base templates (seeds are
  per-pair offsets). Use the default seed 7 for the committed dataset; changing
  seed does not produce a fully independent dataset.
- The accessibility tree is authoritative for state but carries no geometry, so the
  a11y control refuses occlusion and clipping by design. For `focus_state` it also
  supplements Playwright's `aria_snapshot` — which omits the active element — with
  `document.activeElement` (`focus_name`), so focus answers come from the live DOM
  focus, not the snapshot alone.
- Spec-side truth (`truth_spec`) assumes `scroll_spacer_px >= 720` always clips the
  primary action, and that all table rows fit in the viewport without computing
  layout height. The shipped dataset is verified by DOM/spec agreement on every
  pair, but a new spec with extreme row counts or spacers needs that geometry
  agreement exercised before its labels are trusted.

## Validation status

Reproduce all of it offline with one command, no key:
`python -m twinsight all --pairs 30 --synthetic blind --run-name demo` (writes
`reports/demo/`, labelled synthetic). `--pairs 30` is 30 pairs per property ×
8 properties = 240 pairs.

- Eight automated gates pass: determinism (byte-identical re-render), zero network,
  perceptual separation, and five injected-defect mutants.
- All three control arms hit their pre-registered fingerprints: blank canvas 0% pair
  accuracy; OCR-only 0% on state properties and 100% on the two text-variant ones;
  accessibility-tree 62.5% overall (100% on the five state properties) and an
  explicit `unable` on the three geometry properties, which the tree cannot answer.
- **Human audit: not yet performed.** The harness exists (`twinsight audit sample`,
  then `twinsight audit score`) and gates on `clean_render_rate >= 0.9875` and
  human-versus-oracle agreement, but no sheets have been returned. Treat label
  validity as machine-verified only.

### Live sample (40-pair subset, real model)

Separate from the synthetic bundle above (never mixed into it): on 6 December 2026,
40 pairs from this dataset (5 per property, 80 images) were run against
`nvidia/nemotron-3.5-super-vl:free` via OpenRouter's free tier, provider-pinned.
78 of 80 calls were served successfully (2 API errors scored unparseable). Results
(`reports/live-sample-nemotron/`): base accuracy 95%, twin 98%, grounded pair
accuracy **92%** (37/40, Wilson 80%–97%), prior-guess 2%; single-frame scoring
overstates by 2pp (95% vs 92%). Per property at n=5: `affordance_state`,
`density_counting` and `label_swap` 80% paired; the other five properties 100%.
Binary-item signal detection: d′ = 3.695, criterion c = −0.014.

Read this as a pipeline smoke sample, not a model ranking: per-property Wilson
intervals at n=5 span 38%–96% / 57%–100%, so property-level differences are not
resolved, and the full 240-pair pinned sweep (Phase 2) has not yet been run.

## Intended use

Evaluating and regression-testing UI agents and GUI-grounding models. Not suitable as
a training corpus without checking for leakage, and not a substitute for
task-success evaluation on a live application.

## Licence

Apache-2.0. Bundled font under SIL OFL 1.1 — see `NOTICE`.
