# TwinSight — verification status (v0.3 + Sprint T1–T3)

Dataset: 240 counterfactual pairs (480 images, 1280x720), 8 properties,
4 archetypes (form, dashboard, table, modal). Dataset digest:
`17a22379557792549c010551a00eb363` (see `datasets/twinsight-v0.3/dataset.json`).

## Verified in this tree (post-sprint T1–T3 integration, 6 Dec 2026)

| Check | Command | Result |
|---|---|---|
| Full test suite | `py -3 -m pytest -q` | **246 passed** (unit, runner chaos, seed independence, Issue #2 CDP & 8 gates, audit calibration, e2e) |
| Browserless CI job | `py -3 -m pytest -q --ignore=tests/test_render.py` | **235 passed** (matches `.github/workflows/ci.yml` `unit` job) |
| Live 3-VLM free sweep | `py -3 -m twinsight run --run-name live-benchmark --models ... --limit 5 --max-tokens 1024` | **240/240 served**, 0 drift, 0 errors, `$0.0000` spend (`Super VL` 85%, `Nano Omni` 88%, `Particle 1` 98%) |
| Live regression gate | `py -3 -m twinsight gate --run-name live-benchmark --dataset datasets/twinsight-v0.3 --baseline baselines/live.json` | **PASS — 28 checks** (`reports/live-benchmark/gate.json`, `synthetic: false`) |
| Pipeline benchmarks | `py -3 scripts/bench_pipeline.py --pairs 2 --out-json reports/benchmarks.json --out-md docs/BENCHMARKS.md` | **2918.1 pairs/s** gen; **p50 1242.7 ms / p95 1930.0 ms** render; **86546.5 img/s** dual-oracle (0 fail) |
| Offline regression gate | `py -3 -m twinsight gate --run-name demo --baseline baselines/main.json` | **PASS — 37 checks**, 3% tolerance (`reports/demo/gate.json`, `SYNTHETIC`) |
| Docker container (Linux `dirgha-server`) | `docker build` (`playwright/python:v1.65.3-noble`) + container `build`/`validate --seed-mode hashed` | **PASS** — `smoke render ok`, **246 passed in 19.90s** inside container, **8/8 gates PASS** (`M2` JS/CDP `max_delta=0.0px`, `M1`/`M4` pipeline traps) |
| Validation gates (Issues #1 & #2) | `validate` + `test_seed_independence.py` + `test_validation_issue2.py` | **8/8 PASS** (determinism, zero network, pHash separation, M1/M4 unified with `pipeline.py`, M2 JS + CDP `DOM.getBoxModel` `max_delta=0.0px`, SHA-256 `seed_mode="hashed"`) |
| Control fingerprints | `reports/demo/failure_map.md` | blank 0%, OCR 25% overall (100% on `label_swap` & `density_counting`), a11y 62.5% overall (100% on 5 state props, `unable` on 3 geometry props) |
| Paired ablation (synthetic blind stand-in) | `reports/demo/failure_map.md` | single-frame 20% vs paired 10% overall; 50% vs 23% on `affordance_state` and `scroll_dependence` |

`--pairs 30` means 30 pairs for each of the eight properties (240 pairs total). `--limit 5` selects 40 stratified pairs (5 pairs/property).

## Scope, stated plainly

- `baselines/main.json` and `reports/demo/` are strictly labelled `SYNTHETIC` and never mixed with live predictions.
- `baselines/live.json` and `reports/live-benchmark/` record real OpenRouter `:free` endpoint telemetry (`synthetic: false`, n=40 pairs/model); full 240-pair paid frontier sweeps remain gated on OpenRouter credits (`--max-usd 40`).
- Human audit ratings have not been collected yet (`twinsight audit sample`/`score` calibration logic is tested across `test_audit_calibration.py`, field ratings await pilot raters).
- One viewport (`1280x720`), one locale, LTR only; mobile and RTL are Phase 3 (`DATA_CARD.md`, `docs/ENTERPRISE_READINESS.md`).

## Roadmap

- Phase 1 + Engineering Sprint (complete): offline synthetic harness, dual DOM/spec + CDP `DOM.getBoxModel` oracle, Issues #1 & #2 closed, pipeline benchmarks, 246 tests, 37-check offline gate + 28-check live 3-VLM comparative gate, `CHANGELOG.md`, Docker appliance.
- Phase 2 (full budget): pinned full 240-pair sweep across paid frontier models (`--max-usd 40`).
- Phase 3: multi-rater human κ collection on the 80-pair audit sheet, mobile viewports, RTL locales.

## Reproduce

```bash
python -m twinsight all --pairs 30 --synthetic blind --run-name demo
python -m twinsight gate --run-name demo --baseline baselines/main.json
python -m twinsight gate --run-name live-benchmark --dataset datasets/twinsight-v0.3 --baseline baselines/live.json
```
