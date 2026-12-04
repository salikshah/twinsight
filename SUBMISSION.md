# TwinSight — submission summary

**One line.** A 240-pair UI-agent benchmark where every pair is rendered twice with one
semantic property flipped, so a model that answers from visual habit is caught by the
pair instead of being credited for it.

**Verified in this build:** 240 counterfactual pairs · 8/8 verification gates · 37-check CI regression gate · one offline command, host or Docker.

## The problem it solves

GUI-agent benchmarks mostly show one screenshot per question. A model that has learned
"primary buttons are usually enabled" scores well without ever reading state, and the
benchmark cannot tell that apart from reading the screen. TwinSight makes the
counterfactual explicit: the same application is rendered again with exactly one thing
changed — the button disabled, a dialog over it, a different tab selected — and an item
counts only when both frames are answered correctly.

## Three findings, each reproducible offline

**1. State is decidable without pixels, and we can prove which items are.** An
accessibility-tree arm with no image access scores **100%** on the five state properties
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
10pp gap is a measurement of what pairing removes.

## What is verified, and what is not

| Claim | Status |
|---|---|
| 240 pairs, two independent truth paths agree on every pair | verified in this build |
| Eight gates (determinism, zero network, perceptual separation, five mutation tests) | 8/8 PASS |
| Three control arms match pre-registered fingerprints | PASS, printed in the report |
| Regression gate on the committed baseline | 37/37 checks, PASS at 3% tolerance |
| Test suite | 73 passed, offline |
| Docker appliance | `docker build -t twinsight:ci .` builds and runs the suite with zero network |
| Real model scores | **not measured in Phase 1** — needs an OpenRouter key |
| Human audit κ | **not measured in Phase 1** — no ratings returned yet |

Every number in the committed bundle comes from a run labelled **SYNTHETIC**: built-in
stand-ins, not a model endpoint. Synthetic and live results are never mixed in one file,
and no claim about model ability is made anywhere in the repository.

## Verify it in one command (no key, ~4 minutes)

```bash
python -m twinsight all --pairs 30 --synthetic blind --run-name demo

# Same run in the pinned container, no host Playwright install:
docker compose run --rm twinsight all --pairs 30 --synthetic blind --run-name demo

# Build the appliance and run all 73 tests inside it:
docker build -t twinsight:ci .
```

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

The generator is the asset: an archetype sweep plus eight property mutators produce
pairs with structural ground truth, so scale is a rendering cost, not an annotation
cost. The human-audit layer sits on top of that — a stratified sheet, agreement scoring
and a κ gate — and the regression gate makes the whole thing usable as a CI check for
UI agents rather than a one-off leaderboard.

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
lands in its own `reports/live` bundle; no model claim is made before it does.

**Phase 3 — scale and κ.** Collect multi-rater annotations on the 80-pair audit sheet
for Cohen's κ calibration, then widen rendering to mobile viewports, additional locales
and RTL. These are the remaining steps between this harness and a publishable dataset.
