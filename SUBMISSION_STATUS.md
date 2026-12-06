# TwinSight — verification status (v0.3)

Dataset: 240 counterfactual pairs (480 images, 1280x720), 8 properties,
4 archetypes (form, dashboard, table, modal). Dataset digest:
`17a22379557792549c010551a00eb363` (see `datasets/twinsight-v0.3/dataset.json`).

## Verified in this tree

| Check | Command | Result |
|---|---|---|
| Test suite | `py -3 -m pytest -q` | 73 passed |
| Full offline pipeline | `python -m twinsight all --pairs 30 --synthetic blind --run-name demo` | build, validate, synthetic run, report, audit sample complete |
| Validation gates | part of `all` (`validate` step) | 8/8 PASS (determinism, zero network, pHash separation, M1-M5 mutants) |
| Regression gate | `python -m twinsight gate --run-name demo --baseline baselines/main.json` | PASS, 37 checks, 3% tolerance |
| Control fingerprints | printed in `reports/demo/failure_map.md` | blank 0%, OCR 25% overall (100% on the 2 text-variant properties), a11y tree 62.5% overall (100% on the 5 state properties, explicit `unable` on the 3 geometry properties) |
| Paired ablation (synthetic blind stand-in) | `reports/demo/failure_map.md` | single-frame 20% vs paired 10% overall; 50% vs 23% on `affordance_state` and `scroll_dependence` |

`--pairs 30` means 30 pairs for each of the eight properties (240 pairs total).

## Scope, stated plainly

- Every Phase 1 number above comes from deterministic built-in stand-ins
  labelled SYNTHETIC. No frontier model has been scored yet; real-model
  scoring is Phase 2 (pinned OpenRouter runner, hard `--max-usd` cap).
- The `blind` stand-in answers binary items by a fixed coin-flip rule. Its
  paired-vs-single-frame drop demonstrates the scoring arithmetic (requiring
  both frames correct removes single-frame guessing credit); it is not
  evidence about any real model's bias.
- Human audit ratings have not been collected. The audit harness
  (`twinsight audit sample` / `score`) is ready; label validity is
  machine-verified only until raters return sheets.
- One viewport (1280x720), one locale, LTR only. Mobile and RTL layouts are
  Phase 3. See `DATA_CARD.md` for the full limitation list, including the
  visibility-filtered text layer caveat for `scroll_dependence` and
  `modal_occlusion`.

## Roadmap

- Phase 1 (complete): offline synthetic harness, dual-oracle ground truth,
  control arms, ablation, 37-check CI gate, Docker appliance.
- Phase 2: pinned frontier-model sweep (3-5 multimodal models, split
  pixel-vs-text reporting, budget-capped).
- Phase 3: multi-rater human calibration on the 80-pair audit sheet
  (Cohen's kappa), mobile viewports, RTL locales.

## Reproduce

```bash
python -m twinsight all --pairs 30 --synthetic blind --run-name demo
python -m twinsight gate --run-name demo --baseline baselines/main.json
# gate passed: 37 checks within 3% tolerance
```
