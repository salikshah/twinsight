# TwinSight — submission summary

**One line.** A 240-pair UI-agent benchmark where every pair is rendered twice with one
semantic property flipped, so a model that answers from visual habit is caught by the
pair instead of being credited for it.

**Verified in this build:** 240 counterfactual pairs · 8/8 verification gates · 37-check CI regression gate · one offline command, host or Docker.

**How it works.** Each item is the same synthetic page rendered twice with exactly one
semantic property flipped (counterfactual pair); the answer is derived twice —
from the rendered DOM and from the generating spec — and the pair ships only if both
agree and the answer flips (dual oracle); every run is scored against three zero-model
control arms (blank, text-only, accessibility tree) with pre-registered fingerprints.
Playwright/Chromium rendering is standard, assembled technology — the new part is
this measurement design and its use as a CI regression gate.

**Scope.** Phase 1 is complete offline on synthetic stand-ins (every number in the
demo bundle is labelled SYNTHETIC). One real model has been run on a 40-pair subset
(see "Live sample" below); the full 240-pair pinned sweep is still Phase 2.

## The problem it solves

GUI-agent benchmarks mostly show one screenshot per question. A model that has learned
"primary buttons are usually enabled" scores well without ever reading state, and the
benchmark cannot tell that apart from reading the screen. TwinSight makes the
counterfactual explicit: the same application is rendered again with exactly one thing
changed — the button disabled, a dialog over it, a different tab selected — and an item
counts only when both frames are answered correctly.

## Three findings, each reproducible offline

**1. State is decidable without pixels, and we can prove which items are.** An
accessibility-tree arm with no image access scores **62.5% overall — 100%** on the five state properties
(affordance, duplicate label, focus, selection, label swap) and returns an explicit
`unable` on the three that are decided by pixels (occlusion, clipping, density). That
bounds exactly what the pixel benchmark is measuring, and gives a floor no model should
fall below.

**2. One property is answerable from text alone, and it is reported, not hidden.**
`density_counting` asks how many table rows are on screen. The text-only control arm
scores **100%** on it, identical to `label_swap` — the answer is legible without a
single pixel. The dataset card and failure map classify two of eight properties as
text-variant and require overall accuracy to be quoted split, so no result quietly
collects credit for text extraction.

**3. Single-frame scoring overstates accuracy by 10 points on the same predictions.**
Re-scoring the identical run one frame at a time gives **20%** where the pair gives
**10%** overall; on `affordance_state`, **50%** where the pair gives **23%**. Because
the unpaired number is an exact re-scoring rather than a simulated weaker model, the
10pp gap is a measurement of what pairing removes. Note on scope: the Phase 1
stand-in used for this demonstration (`blind`) answers binary items by a fixed
coin-flip rule, so part of the drop is the arithmetic of requiring both frames
correct (chance falls from p to roughly p²). The ablation therefore proves the
scoring rule removes single-frame guessing credit; it is not evidence about any
real model's prior bias, which Phase 2 measures directly.

## What is verified, and what is not

| Claim | Status |
|---|---|
| 240 pairs, two independent truth paths agree on every pair | verified in this build |
| Eight gates (determinism, zero network, perceptual separation, five mutation tests) | 8/8 PASS |
| Three control arms match pre-registered fingerprints | PASS, printed in the report |
| Regression gate on the committed baseline | 37/37 checks, PASS at 3% tolerance |
| Test suite | 73 passed, offline |
| Docker appliance | `docker build -t twinsight:ci .` builds the pinned image and runs the suite; page rendering at run time makes zero network requests (the one-time image build fetches Python packages) |
| Real model scores (full 240-pair sweep) | **not yet run** — Phase 2; a 40-pair live subset exists (below) |
| Human audit κ | **not measured in Phase 1** — no ratings returned yet |

Every number in the committed demo bundle comes from a run labelled **SYNTHETIC**:
built-in stand-ins, not a model endpoint. Synthetic and live results are never mixed
in one file. The one live result in the repository is the separate 40-pair subset
below, kept in its own bundle (`reports/live-sample-nemotron/`).

## Live sample (subset, real model) — separate from the synthetic bundle

On 6 December 2026 the dataset was run against one real vision model:
`nvidia/nemotron-3.5-super-vl:free` via OpenRouter's free tier, provider-pinned
(78 of 80 calls served by Nvidia; 2 API errors scored unparseable). The subset is
40 pairs from `twinsight-v0.3` (digest `17a22379`) — 5 pairs per property, 80 images.
This is a smoke sample of the pipeline against a live endpoint, **not** the full
240-pair sweep, and its numbers never enter the synthetic tables above.

| Model | Base | Twin | Grounded (pair) | Prior-guess |
|---|---|---|---|---|
| `nvidia/nemotron-3.5-super-vl:free` (n=40) | 95% | 98% | **92%** (37/40, Wilson 80%–97%) | 2% |

Single-frame scoring reads 95% where paired scoring reads 92% — a 2pp overstatement
on this model at this size. Per property (paired accuracy, n=5 each):
`affordance_state` 80% (base 100 / twin 80), `density_counting` 80% (base 80 /
twin 100), `label_swap` 80% (base 80 / twin 100); `modal_occlusion`,
`duplicate_label`, `scroll_dependence`, `focus_state` and `selection_state` 100%.
Signal detection on binary items: d′ = 3.695, criterion c = −0.014.

Honest reading: this is a capable model on this subset, and a criterion near zero
means no prior bias was measured at n=40. Do not over-claim from it — per-property
Wilson intervals at n=5 span 38%–96% (80% properties) and 57%–100% (100%
properties), so property-level differences are not resolved. The full pinned
240-pair sweep (Phase 2, 3–5 models) remains the measurement that counts. Bundle:
`reports/live-sample-nemotron/` (`failure_map.md/json`, `predictions.jsonl`,
`manifest.json`).

## Verify it in one command (no key, ~4 minutes)

```bash
python -m twinsight all --pairs 30 --synthetic blind --run-name demo

# Same run in the pinned container, no host Playwright install:
docker compose run --rm twinsight all --pairs 30 --synthetic blind --run-name demo

# Build the appliance and run all 73 tests inside it:
docker build -t twinsight:ci .
```

`--pairs 30` means 30 pairs for each of the eight properties: 30 × 8 = 240 pairs
(480 images).

Then open:

- `reports/demo/failure_map.md` — headline, controls, per-property rates, unpaired ablation
- `reports/demo/audit/review_sheet.html` — the 80-pair human-audit sheet, images embedded
- `reports/demo/gallery/` — base/twin pairs side by side with the changed element marked

The regression gate runs against the committed baseline and exits non-zero on drift:

```bash
python -m twinsight gate --run-name demo --dataset datasets/twinsight-v0.3 --baseline baselines/main.json
# gate passed: 37 checks within 3% tolerance
```

With a key:

```bash
export OPENROUTER_API_KEY=sk-or-...
python -m twinsight run --run-name live --controls --max-usd 20
python -m twinsight report --run-name live
```

## Why this is a data product, not a demo

An archetype sweep plus eight property mutators produce pairs with structural ground
truth, so scale costs rendering time, not annotation time. On top of that sit a
stratified human-audit sheet (80 pairs, agreement scoring, a κ gate) and a regression
gate that makes the dataset usable as a CI check for UI agents, not a one-off
leaderboard.

## Evaluation Scope & Roadmap

**Phase 1 — complete: deterministic baseline.** 240 counterfactual pairs across four UI
archetypes at 1280×720 LTR, a dual DOM/spec oracle, 8/8 pipeline gates, a 37-check CI
regression gate, 73 passing tests, and a Docker appliance that reproduces the run
offline. Phase 1 proves the harness. Its metrics are a **synthetic baseline**, not a
model result.

The Phase 1 measurement boundary is explicit: two of eight properties are
text-answerable; one viewport, one locale, LTR only; four synthetic archetypes; and
per-property intervals of roughly ±11–18pp at 30 pairs. The accessibility oracle bounds
the task set but does not compete with a VLM, and no human κ has been collected.

**Phase 2 — pinned frontier sweep.** Score three to five frontier multimodal models
through the provider-pinned runner with `allow_fallbacks: false` and a `--max-usd 40`
ceiling, publishing split pixel-versus-text accuracy per property. Every live result
lands in its own bundle. The 40-pair subset above is a pipeline smoke sample, not
this sweep; no full-sweep model claim is made before it runs.

**Phase 3 — scale and κ.** Collect multi-rater annotations on the 80-pair audit sheet
for Cohen's κ calibration, then widen rendering to mobile viewports, additional locales
and RTL. These are the remaining steps between this harness and a publishable dataset.
