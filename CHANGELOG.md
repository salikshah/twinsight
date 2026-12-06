# Changelog

All notable changes to TwinSight are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
the `version` in `pyproject.toml` / `twinsight.__version__`.

Release records in this repository: no git tags or releases exist, so dates
below are commit dates and sections for pre-commit versions state only what
repository records support.

## [Unreleased]

### Added

- **Multi-model free VLM evaluation & runner upgrade (`T1`):** Upgraded `twinsight/runner/client.py` and `twinsight/__main__.py` with configurable `--max-tokens` (default `1024`, included in cache keys so truncated runs are never reused), provider-pinned `:free` endpoints (`allow_fallbacks: false`), `--preset free-vlm` / `--tiers` / `--models` selection, deterministic pair-complete stratified `--limit` sampling, read-only OpenCode/env credential lookup, per-call telemetry, and error records instead of aborting sweeps. Executed a live 240-call sweep (`reports/live-benchmark/`, `baselines/live.json`, `synthetic: false`) across `nvidia/nemotron-3.5-super-vl:free` (85% paired), `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` (88% paired), and `particle-ai/particle-1:free` (98% paired) at n=40 pairs/model; `28/28` live gate checks pass.
- **GitHub Issue #1 & #2 closures (`T2`):** Added domain-separated SHA-256 `derive_seed(master_seed, prop, index)` and `--seed-mode hashed` (`twinsight/generate/factory.py`, `pipeline.py`, `__main__.py`), keeping `--seed-mode offset` as default for v0.3 digest (`17a22379`) parity (`tests/test_seed_independence.py`). Unified `pipeline.validate_spec_dom`/`validate_pair` with `suite.M1_SPEC_LIE` & `M4_NOOP_TWIN`, added independent CDP `DOM.getBoxModel` box cross-checks in `Renderer.render()` + `M2_BBOX_REMEASURE`, and added pytest coverage across all 8 validation gates (`tests/test_validation_issue2.py`).
- **Pipeline benchmarks & audit calibration (`T3`):** Added `scripts/bench_pipeline.py` (writes `reports/benchmarks.json` and [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md)), multi-rater Cohen's kappa & `clean_render_rate` boundary suite (`tests/test_audit_calibration.py`), [`docs/ENTERPRISE_READINESS.md`](docs/ENTERPRISE_READINESS.md), and this Keep-a-Changelog file.

### Changed

- `twinsight/__main__.py` (`cmd_gate` / `cmd_report`) falls back to committed `reports/<run-name>/predictions.jsonl` when gitignored `runs/<run-name>/` is absent on fresh clones so `twinsight gate --run-name live-benchmark --baseline baselines/live.json` reproduces cleanly out of the box.

### Removed

- Removed accidental `twinsight-head.bundle` artifact swept into `03d1b19`.

## [0.3.0] - 2026-12-06

Introduced in the first code commit (`ed8b33e`, 2026-12-03) and hardened through
`03d1b19` (2026-12-06) without a version bump. Dataset `twinsight-v0.3`:
240 counterfactual pairs (480 images, 1280x720), 8 properties x 30 pairs,
4 archetypes, digest prefix `17a22379`.

### Added

- Counterfactual pair pipeline: spec parameter sweep, eight twin mutators
  (one semantic flip per pair), and dual-oracle ground truth derived
  independently from rendered DOM geometry and from the spec alone. A pair is
  emitted only if both paths agree, the answer flips, and neither answer is
  degenerate.
- Eight validation gates: determinism (byte-identical re-render), zero network
  (routes aborted and asserted), pHash separation (pHash16 distance plus
  changed-pixel fraction), and mutants M1-M5 (spec lie, bbox re-measure,
  disabled-visible, noop twin, occlusion hit-test).
- Three control arms with pre-registered fingerprints in
  `twinsight/validate/controls.py`: blank canvas, OCR-only text layer, and
  accessibility-tree oracle (explicit `unable` on the geometry properties).
- One-command offline demo: `python -m twinsight all --pairs 30 --synthetic
  blind --run-name demo` rebuilds the dataset, runs the eight gates, scores
  synthetic stand-ins plus controls, and writes the failure map, gallery, and
  audit sheet with no API key.
- Scoring: Wilson intervals, exact McNemar, signal-detection d'/criterion,
  the Grounded/Prior-guess/Anti-prior/Blind-fail 2x2 decomposition, and the
  exact single-frame (unpaired) ablation.
- Provider-pinned OpenRouter runner: `allow_fallbacks: false`, serving
  provider/model recorded per call, transcript cache, hard `--max-usd` cap,
  and synthetic stand-ins (`grounded`, `prior_biased`, `blind`) whose bundles
  are labelled SYNTHETIC and never mixed with live results.
- Regression gate (`twinsight/gate.py`, 37 checks at 3pp tolerance on the demo
  run): dataset-digest change, coverage shrink, synthetic/real mismatch,
  serving-model drift, unparseable/error rates, and missing usage refuse the
  merge. Per-engine worst-case integrity rates added in the hardening commit.
- Human audit harness: stratified blinded sampling, self-contained review
  sheet, and scorer gating on `clean_render_rate >= 0.9875`, human-vs-oracle
  agreement (Cohen's kappa, falling back to raw agreement for a single-class
  oracle), and `kappa_irr >= 0.80` for a second rater.
- Docker appliance on the pinned `playwright/python:v1.65.3-noble` image,
  `docker compose` service, and a GitHub Actions workflow (browserless unit
  job, full suite plus build/validate in the image, offline gate).
- Live 40-pair smoke sample (`reports/live-sample-nemotron/`, Nemotron 3.5
  Super VL free tier, 2026-12-06), kept separate from synthetic bundles.
- Submission artifacts: `SUBMISSION.md`/`SUBMISSION.html`/PDF/PPTX deck, demo
  storyboard and stills (`docs/`, `docs/demo/shots/`), `QA_REPORT.md`,
  `SESSION_LOG.md`, `DATA_CARD.md`, and `SUBMISSION_STATUS.md`.

### Changed

- Playwright pinned to exactly `1.65.3` in `pyproject.toml` and the Docker
  image; the first code commit carried the open range `>=1.45`.
- Modal implemented as a real rendered archetype, not only a covering state
  (`03d1b19`).
- Dataset rebuilt with dataset-relative image paths during hardening; digest
  and baselines re-recorded (`03d1b19`).
- Submission report presentation and phone-width table fitting refreshed
  (`a2060ba`, `11ebcdf`, `edacc82`); demo stills recaptured.

### Fixed

- Control fingerprints actually enforced: `fingerprint_ok` was dead code, so
  the documented blank/OCR/a11y fingerprints were never checked (`ed8b33e`).
  The fingerprint test now fails instead of skipping when the dataset is
  missing (`c92f329`).
- Text layer and DOM truth now share one visibility constant instead of
  divergent `0.99`/`0.999` thresholds (`ed8b33e`).
- Stimulus tablist/tabpanel ARIA wiring completed (`aria-controls`, ids) and
  the undefined `--m` token on activity rows fixed (`ed8b33e`).
- Review sheet: labelled question groups and note field, live pair counter,
  keyboard-operable enlarge dialog with focus restore (`ed8b33e`).
- Provider-drift check compares the full model identifier with only routing
  decorations (`:free`, `:nitro`) stripped, so a substituted model sharing a
  name tail is caught (`6c016d1`).
- Gate integrity uses worst per-engine unparseable/error rates instead of
  pooled rates that diluted a single engine's failures (`03d1b19`).
- Strict integer parsing for count answers (rejects non-integral and
  non-finite values instead of truncating) and last-wins deduplication of
  duplicate audit annotations before scoring (`03d1b19`).
- Demo storyboard shot 7 now quotes the gate command that actually runs
  (QA report finding B1, `ddcc508`).
- Dead imports removed (`581a07a`, `414e19d`).

## [0.2.0]

No date recorded: this version predates the first commit and has no tag.
What follows is limited to the working-tree build reported in
`docs/SESSION_LOG.md` Turn 4 (dataset `datasets/twinsight-v0.2`, 30 pairs per
property, nothing committed at the time). Reported checks at that point:
build 240 pairs / 480 screenshots with zero failures, `validate` 8/8 gates,
`pytest` 26 passed.

### Added

- Runnable benchmark build: Playwright renderer measuring bounding boxes,
  hit-test occlusion, focus, and viewport clipping; bundled OFL font; zero
  network requests per page.
- Parameter sweep and eight-property twin mutator in
  `twinsight/generate/factory.py`.
- Two independent truth paths (DOM vs spec), eight validation gates, five
  mutants, and blank + OCR control arms.
- 2x2 scoring decomposition with Wilson intervals, McNemar, and d'/criterion.
- Provider-pinned OpenRouter client with transcript cache and synthetic
  stand-ins; `reports/dryrun` failure map and error gallery.

### Changed

- `density_counting` reclassified from text-invariant to text-variant after
  the OCR control scored 100% on it (`docs/SESSION_LOG.md` Turn 4).

## [0.1.0]

No date recorded, and no 0.1.0 artifact, tag, dataset directory, or commit
exists in this repository. The earliest recorded work is the research,
design corrections, and open-source reuse audit in `docs/SESSION_LOG.md`
Turns 1-3, which fed the pre-commit build recorded as 0.2.0 above. This
section is retained so the version line is complete; no features are claimed
here without a repository source.
