# Changelog

All notable changes to TwinSight are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.3.0] — 2026-12-06

### Added

- **Comparative multi-model free VLM evaluation & runner hardening:** Extended `twinsight/runner/client.py` and `twinsight/__main__.py` with cache-keyed `--max-tokens` (default `1024`), provider-pinned endpoints (`allow_fallbacks: false`), `--preset free-vlm` / `--tiers` / `--models` selection, stratified pair-complete `--limit` sampling, per-call latency/usage telemetry, and structured error recording. Added a 40-pair comparative benchmark across three OpenRouter `:free` vision models (`reports/live-benchmark/`, `baselines/live.json`, `240/240` calls served, `28/28` live gate checks passing).
- **Domain-separated SHA-256 seeding (`--seed-mode hashed`):** Added `derive_seed(master_seed, prop, index)` across `twinsight/generate/factory.py`, `pipeline.py`, and `__main__.py` while preserving `--seed-mode offset` as default for `twinsight-v0.3` digest (`17a22379`) parity (`tests/test_seed_independence.py`).
- **Dual-oracle & CDP `DOM.getBoxModel` box cross-check:** Unified `pipeline.validate_spec_dom` and `validate_pair` with `M1_SPEC_LIE` / `M4_NOOP_TWIN`, added independent CDP `DOM.getBoxModel` layout verification inside `Renderer.render()` and `M2_BBOX_REMEASURE`, and added full 8-gate test coverage (`tests/test_validation_issue2.py`).
- **Pipeline micro-benchmarks, audit calibration & enterprise guide:** Added `scripts/bench_pipeline.py` (generating `reports/benchmarks.json` and [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md)), multi-rater Cohen's kappa calibration tests (`tests/test_audit_calibration.py`), [`docs/ENTERPRISE_READINESS.md`](docs/ENTERPRISE_READINESS.md), and [`AGENTS.md`](AGENTS.md).

### Baseline Dataset & Offline Verification

- **Counterfactual dataset (`twinsight-v0.3`):** 240 pairs (480 offline Chromium renders, `1280x720`, bundled Liberation Sans fonts, zero network requests) across 4 UI archetypes and 8 properties (`6` pixel-decided + `2` text-variant).
- **Zero-model control arms & single-frame ablation:** `control_blank` (`0%`), `control_ocr` (`25%` overall, `100%` text-variant), `control_a11y` (`62.5%`), plus deterministic blind stand-in ablation (`20% -> 10%` overall, `50% -> 23%` on `affordance_state` & `scroll_dependence`).
- **Human audit & Docker CI appliance:** Standalone 80-pair offline audit HTML workspace with Cohen's kappa scoring, `37`-check offline regression gate (`baselines/main.json`), and zero-network container execution (`Dockerfile`, `docker-compose.yml`).
