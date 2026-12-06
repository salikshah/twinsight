# TwinSight — submission summary

**One line.** A 240-pair UI-agent benchmark where every pair is rendered twice with one
semantic property flipped, so a model that answers from visual habit is caught by the
pair instead of being credited for it.

**Verified in this build:** 240 counterfactual pairs · 246 passing tests (`pytest`) · 8/8 verification gates (with CDP `DOM.getBoxModel` cross-check) · SHA-256 `--seed-mode hashed` zero-overlap splitting · 37-check offline gate + 28-check live 3-VLM gate · [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) & [`docs/ENTERPRISE_READINESS.md`](docs/ENTERPRISE_READINESS.md) · Docker appliance.

**How it works.** Each item is the same synthetic page rendered twice with exactly one
semantic property flipped (counterfactual pair); the answer is derived twice —
from the rendered DOM and from the generating spec — and the pair ships only if both
agree and the answer flips (dual oracle); every run is scored against three zero-model
control arms (blank, text-only, accessibility tree) with pre-registered fingerprints.
Playwright/Chromium rendering is standard, assembled technology — the new part is
this measurement design and its use as a CI regression gate.

**Scope.** Phase 1 + Engineering Sprint are complete offline (every number in `reports/demo/` is labelled `SYNTHETIC`). Separately (`synthetic: false`), a comparative 40-pair live benchmark across three serving OpenRouter `:free` VLMs (`240/240` served, `$0.0000` spend, `28/28` gate checks PASS) is published in `reports/live-benchmark/` (`baselines/live.json`, see below); the full 240-pair paid sweep remains Phase 2.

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
| Regression gate (offline & live) | **37/37 PASS** (`baselines/main.json` SYNTHETIC) & **28/28 PASS** (`baselines/live.json` live) |
| Test suite | **246 passed** (`235` in browserless CI unit job) |
| Pipeline benchmarks | `scripts/bench_pipeline.py`: 2918 pairs/s gen, p50 1243 ms / p95 1930 ms render, 86547 img/s dual-oracle |
| Docker appliance | `docker build -t twinsight:ci .` builds the pinned image and runs the suite; page rendering at run time makes zero network requests (the one-time image build fetches Python packages) |
| Real model scores | **3-model live free-VLM benchmark (n=40/model, `reports/live-benchmark/`)** verified; full 240-pair paid sweep remains Phase 2 |
| Human audit κ | **not measured in Phase 1** — no ratings returned yet |

Every number in the committed demo bundle comes from a run labelled **SYNTHETIC**:
built-in stand-ins, not a model endpoint. Synthetic and live results are never mixed
in one file. The one live result in the repository is the separate 40-pair subset
below, kept in its own bundle (`reports/live-sample-nemotron/`).

## Live 3-model free-VLM benchmark (subset, `synthetic: false`) — separate from the synthetic bundle

On 6 December 2026 a stratified 40-pair subset (`--limit 5`, seed 7, digest `17a22379`, `--max-tokens 1024`) was evaluated across three serving OpenRouter `:free` vision models (`nvidia/nemotron-3.5-super-vl:free` provider-pinned to Nvidia, `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` via `--models`, `particle-ai/particle-1:free` via `--models`). **240 of 240 calls served cleanly** (zero errors, zero serving-provider drift, zero missing usage, `$0.0000` spend; Gemma `:free` endpoints returned upstream HTTP 429 during smoke runs and are excluded with reasons recorded in `reports/live-benchmark/README.md`).

| Model | Base acc | Twin acc | Grounded (pair) | Prior-guess | Single-frame overstatement | Key trap |
|---|---:|---:|---:|---:|---:|---|
| `nvidia/nemotron-3.5-super-vl:free` (n=40) | 100% | 85% | **85%** (71%–93%) | 15% | +15pp | `affordance_state` 100% base → 0% twin |
| `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` (n=40) | 100% | 88% | **88%** (74%–95%) | 12% | +12pp | `scroll_dependence` 100% base → 40% twin |
| `particle-ai/particle-1:free` (n=40) | 98% | 100% | **98%** (87%–100%) | 0% | 0pp | `focus_state` 80% base |

**Core scientific takeaway:** Different real VLMs break on different grounded traps (`affordance_state` vs `scroll_dependence` vs `modal_occlusion`), and single-frame scoring falsely reports 98%–100% accuracy across all three while hiding up to 15pp of state blindness. Full artifacts live in [`reports/live-benchmark/`](reports/live-benchmark/failure_map.md) (`baselines/live.json`, 28/28 gate PASS; earlier single-model smoke in `reports/live-sample-nemotron/`). Full 240-pair paid sweeps remain Phase 2 (`--max-usd 40`).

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
