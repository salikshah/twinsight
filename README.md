# TwinSight

TwinSight is a benchmark for UI agents and vision-language models that tests whether
they read interface *state* — enabled, covered by a dialog, selected, focused — from
a screenshot, instead of guessing what a UI usually shows.

The problem: most GUI benchmarks show one screenshot per question. A model can score
well by answering from habit ("the main button is usually clickable") without reading
the screen, and a single-frame score cannot tell habit from reading.

How TwinSight works, in three parts:

1. **Counterfactual pairs.** Every item is the same synthetic page rendered twice with
   exactly one semantic property flipped (a button disabled, a dialog opened over it,
   a different tab selected). The correct answer must change between the two frames,
   and an item counts only when both frames are answered correctly.
2. **Dual-oracle ground truth.** Each answer is derived twice, independently — once
   from the rendered DOM (geometry, computed style, hit-testing) and once from the
   generating spec alone. A pair ships only if both paths agree and the answers flip,
   so no human label sits between the generator and the ground truth.
3. **Control arms.** Three zero-model scorers (blank, text-only, accessibility-tree)
   with pre-registered fingerprints bound what each input channel can answer, so a
   model result is always read against known floors.

The rendering machinery (Playwright/Chromium, DOM APIs) is standard, assembled
technology. What is new is the measurement design around it: paired frames with a
guaranteed answer flip, the dual-oracle agreement requirement, pre-registered control
fingerprints, and paired scoring — used as a CI regression gate for UI agents.

240 pairs, 480 rendered images, 8 properties (30 pairs per property), 4 archetypes.
Every image is synthetic: no customer data, no scraped screenshots.

**Honest scope.** Phase 1 + our hardening sprint are complete offline (`246` tests, 8/8 gates, `37/37` offline regression checks, CDP `DOM.getBoxModel` geometry cross-check, `--seed-mode hashed` zero-overlap splitting, pipeline benchmarks): demo numbers in `reports/demo/` are labelled SYNTHETIC. Separately (`synthetic: false`), a comparative 40-pair live free-VLM benchmark across three serving OpenRouter endpoints (`nvidia/nemotron-3.5-super-vl:free`, `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free`, `particle-ai/particle-1:free`, 240/240 calls served, `28/28` live gate checks PASS) is published in [`reports/live-benchmark/`](reports/live-benchmark/README.md) (`baselines/live.json`, `$0.0000` spend); full 240-pair paid frontier sweeps remain gated on OpenRouter billing (see Phase 2 and [`docs/ENTERPRISE_READINESS.md`](docs/ENTERPRISE_READINESS.md)).

## The pipeline

```mermaid
flowchart LR
  S["JSON UI spec<br/>4 archetypes · 8 properties"] --> M["Twin mutator<br/>one semantic flip per pair"]
  M --> R["Dual-oracle render<br/>DOM geometry + spec truth"]
  R --> G["8 verification gates<br/>determinism · zero network · pHash · M1–M5"]
  G --> C["37-check CI gate<br/>baseline parity at 3pp"]
  C --> O["reports/demo<br/>failure map · audit sheet · gallery"]
```

A pair is emitted only when both render passes complete, both truth paths agree, and
the twin inverts the base answer. The gates reject the run rather than repair it.

## The insight

Two design choices make the labels trustworthy. Both are cheap to verify.

**1. Paired rendering makes ground truth structural, not annotated.** The twin is
produced by mutating the *spec* that generates the page, not by editing a screenshot.
A pair ships only if two independent code paths agree on the answer — one measuring
the rendered DOM (geometry, computed style, hit testing), one reading the spec alone —
and the twin's answer differs from the base's. No human label sits between the
generator and the ground truth, so there is no annotator error on the primitives and
no way for a generator bug to hide behind its own bookkeeping: `validate` injects a
lying spec (M1) and the cross-check catches it.

**2. The accessibility tree is a free, independent state oracle.** It is authoritative
for *state* — enabled, disabled, selected, focused — because that is the one job it
exists to do, and it carries no geometry at all. So it answers five of the eight
properties perfectly and returns `unable` on the three that are decided by pixels:

| Arm | Pair accuracy | What that proves |
|---|---|---|
| `control_a11y` (tree only) | **62.5% overall** — **100%** on affordance, duplicate_label, selection, focus, label_swap | those five are decidable from state alone |
| `control_a11y` (tree only) | explicit `unable` on occlusion, scroll, density | those three are genuinely pixel questions |
| `control_ocr` (text only) | **100%** on label_swap and density_counting, **0%** on the other six | which items are text-answerable |
| `control_blank` (nothing) | **0%** | the scoring gives nothing away |

The tree arm is what stops the benchmark from claiming more than it tests: if a model
scores below the tree on `affordance_state`, the failure is reading state, not seeing
pixels — and if the tree also failed there, the task itself would be unsound.

## Run it now — one command, no API key

```bash
python -m twinsight all --pairs 30 --synthetic blind --run-name demo

# The same run in the pinned container; no host Playwright install.
docker compose run --rm twinsight all --pairs 30 --synthetic blind --run-name demo

# Build the container appliance (image build fetches Python packages once;
# page rendering inside the container makes zero network requests):
docker build -t twinsight:ci .
```

Rebuilds the dataset from scratch, runs the eight gates, scores a synthetic
stand-in plus all three control arms, and writes a complete bundle. About four
minutes on a laptop; needs Chromium via Playwright, no network at run time, no
secrets. (`--pairs 30` means 30 pairs for each of the eight properties: 240
pairs in total.) The container pins the browser, OS, Python minor and font
set; once built, page rendering makes zero network requests.

| Output | What a judge sees |
|---|---|
| `reports/demo/failure_map.md` | headline table, controls, per-property rates, 2×2 decomposition |
| `reports/demo/audit/review_sheet.html` | the human-audit sheet, 80 sampled pairs, images embedded |
| `reports/demo/gallery/` | six side-by-side base/twin pairs with the changed element marked |
| `reports/demo/failure_map.json` | every number above, machine-readable |

> **The demo run is labelled SYNTHETIC.** Its predictions come from built-in
> stand-ins, not from a model endpoint. It proves the pipeline and the controls; it
> says nothing about any VLM. Synthetic and live numbers are never mixed in one file.

### Run real or free vision models

```bash
export OPENROUTER_API_KEY=sk-or-...            # or OpenCode credential store
python -m twinsight tiers                      # print the pinned paid + free model table
python -m twinsight run --run-name live --preset free-vlm --limit 5 --max-tokens 1024
python -m twinsight run --run-name custom --models nvidia/nemotron-3.5-super-vl:free,nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free,particle-ai/particle-1:free --limit 5
python -m twinsight report --run-name live-benchmark
python -m twinsight gate --run-name live-benchmark --dataset datasets/twinsight-v0.3 --baseline baselines/live.json
```

`run` pins verified providers with `allow_fallbacks: false`, records the actual
serving provider and token usage on every call, isolates cache keys by budget and
provider pin, supports pair-complete stratified sampling (`--limit`), and enforces
`--max-usd` as a hard spend cap. For `--seed-mode hashed`, see `python -m twinsight build --help`.

## What the controls found: a text shortcut on `density_counting`

`density_counting` asks how many table rows are on screen. The text-only arm scores
**100%** on it (30/30 pairs), the same as on `label_swap`. That is not a bug in the
scoring; it is a property of the item, and it is reported rather than hidden:

- the task is real and the ground truth is geometric (rows fully inside the viewport,
  by the same rule the truth path uses), but
- the answer is recoverable without looking at a single pixel, because row *n* of a
  table is legible text.

So `label_swap` and `density_counting` are classified **text-variant**, not
text-blind, and the failure map says so per property. Anyone quoting a model's
overall accuracy on TwinSight should quote it as `6/8 pixel-decided properties +
2/8 text-answerable`, or split the score. Treat the OCR arm's 100% as evidence about
the item, never as evidence that a model can count.

## Single-frame evaluation overstates accuracy

A single-frame evaluator — the usual setup for GUI grounding — sees one screenshot per
call, which is the base variant. Re-scoring the same predictions one frame at a time
is therefore exact, not a simulation of a weaker model:

| Model (synthetic stand-in) | Unpaired, one frame | Paired, both frames | Overstatement |
|---|---|---|---|
| overall | **20%** | **10%** | **10pp** |
| affordance_state | 50% | 23% | 27pp |
| scroll_dependence | 50% | 23% | 27pp |
| modal_occlusion | 43% | 30% | 13pp |
| density_counting | 13% | 0% | 13pp |

A model that gets the base frame right by habit keeps that credit in a single-frame
benchmark even though the paired twin proves it was answering from the prior. The
control arms show the same gap at zero (they are deterministic by construction), which
is what makes the stand-in's 10pp a real signal rather than scoring noise.

## The eight properties

| Property | The twin flips | Answer type |
|---|---|---|
| `affordance_state` | primary action enabled ↔ disabled | yes/no |
| `modal_occlusion` | dialog covers the primary action ↔ it does not | yes/no |
| `duplicate_label` | which of two identical buttons is live | first/second |
| `scroll_dependence` | primary action fully inside the viewport ↔ clipped | yes/no |
| `density_counting` | two more table rows | integer |
| `focus_state` | which form field holds focus | label |
| `selection_state` | which tab is selected | tab name |
| `label_swap` | the primary button's label changes | label |

## How ground truth is built

`pipeline.py` renders, then derives each answer twice — `validate/truth_dom.py` from
measured geometry and computed style, `spec/truth_spec.py` from the spec — and refuses
the pair if they disagree, if the answers do not flip, or if either is degenerate.

`validate/suite.py` gates the result with eight checks and exits non-zero on any
failure:

- `determinism` — two renders of the same spec are byte-identical
- `no_network` — every page makes zero HTTP(S) requests (routes aborted; asserted)
- `phash_separation` — base and twin are perceptually distinct (median pHash16
  distance 57, median 0.76% of pixels changed, zero identical pairs)
- `M1_SPEC_LIE` — a lying spec is caught by the DOM/spec cross-check (unified via `pipeline.validate_spec_dom`)
- `M2_BBOX_REMEASURE` — boxes are re-measured and cross-checked against independent CDP `DOM.getBoxModel` (`max_delta=0.0px`)
- `M3_DISABLED_VISIBLE` — a disabled attribute survives into measured state
- `M4_NOOP_TWIN` — an unmutated twin is caught by the flip assertion (`pipeline.validate_pair`)
- `M5_OCCLUSION` — occlusion is found by hit testing, not assumed from the spec

Each of the three control arms also has a pre-registered fingerprint, and the failure
map prints PASS/FAIL per arm rather than asserting it in prose:
`twinsight/validate/controls.py::expectations` is compared against the scored result,
including the a11y arm's refusals (a refusal only counts if the arm declines every
item).

## Metrics

`Ground` / `Prior-guess` / `Anti-prior` / `Blind-fail` is a 2×2 per pair, so the
report separates "knew it" from "guessed it and the guess survived the flip".
Pair accuracy carries Wilson intervals, paired differences use McNemar, and binary
properties get d′ and criterion *c* (low d′ = cannot see the difference; large |c| =
answering from the prior). Guardrail advice is emitted only where the interval
supports the claim — on the synthetic stand-in it is withheld for properties where it
would be noise.

## Human audit (harness ready, ratings not yet collected)

```bash
python -m twinsight audit sample --per-property 10 --out audit/    # 80 pairs
python -m twinsight audit score --annotations annotations-r1.json --key audit/audit_key.json
```

Raters open `review_sheet.html`, answer three yes/no questions, mark a defect class and
move with `j`/`k`. The sheet is self-contained (images embedded), labelled for screen
readers, keyboard operable, and works at phone width. Scoring gates on
`clean_render_rate >= 0.9875` and human-versus-oracle agreement, with Cohen's κ that
falls back to raw agreement when the oracle is single-class.

**No ratings have been returned.** Label validity is machine-verified only; say so
when citing results, and treat any κ figure as unmeasured until a sheet comes back.

## Regression gate for UI agents

```bash
# record a baseline from a run you trust, then fail merges that regress it
python -m twinsight gate --run-name good --baseline baselines/live.json \
    --write-baseline baselines/live.json
python -m twinsight gate --run-name candidate --baseline baselines/live.json
```

Compares a run against a recorded baseline and exits non-zero on an accuracy drop
beyond tolerance (default 3pp, per property and overall), coverage shrink, dataset
digest change, synthetic/real mismatch, serving-provider drift, unparseable-rate
spikes, or missing usage. On the demo run: **37 checks within 3% tolerance, PASS**.

The committed `baselines/main.json` is recorded from the synthetic demo, because no
key was available here. A live run compared against it fails on purpose at the
synthetic/real check — record a live baseline first, as above.

`Dockerfile` pins `mcr.microsoft.com/playwright/python:v1.65.3-noble` and asserts zero
network during the build; `docker build -t twinsight:ci .` then runs the full 73-test
suite inside the image. `docker compose run --rm twinsight ...` mounts `reports/`,
`runs/`, `datasets/` and `baselines/`, so the bundle and baseline survive the
container. `.github/workflows/ci.yml` runs a browserless unit job, the full suite plus
build/validate in the image, an offline gate that needs no secrets, and a manual
`--max-usd 40` sweep. No GitHub Actions run has executed yet; the checks reported here
were run locally and in the cloud sandbox recorded in `SUBMISSION_STATUS.md`.

## Evaluation Scope & Roadmap

**Phase 1 + Sprint — complete and reproducible offline (`246` tests PASS).** The committed baseline is 240 counterfactual pairs, 480 renders, four archetypes, eight properties, SHA-256 zero-overlap split option (`--seed-mode hashed`), dual DOM/spec + independent CDP `DOM.getBoxModel` verification, 8/8 pipeline gates, 37/37 offline regression checks, reproducible benchmarks ([`docs/BENCHMARKS.md`](docs/BENCHMARKS.md)), Keep-a-Changelog history ([`CHANGELOG.md`](CHANGELOG.md)), enterprise CI architecture ([`docs/ENTERPRISE_READINESS.md`](docs/ENTERPRISE_READINESS.md)), and a Docker appliance. Every number in `reports/demo/` is labelled **SYNTHETIC**. Separately (`synthetic: false`), `reports/live-benchmark/` (`baselines/live.json`, 28/28 gate PASS) measures three serving OpenRouter `:free` models at n=40 pairs/model (240/240 served calls: `Super VL` 85% with `-15pp` unpaired gap on `affordance_state`, `Nano Omni` 88% with `-12pp` gap on `scroll_dependence`, `Particle 1` 98%).

What Phase 1 covers, exactly:

- **Two of eight properties are text-answerable** — `label_swap` and
  `density_counting` (see the OCR shortcut above). Overall accuracy mixes
  pixel-decided and text-decided items unless split.
- **One viewport, one locale, LTR only** — 1280×720 at DSF 1. `validate` refuses
  other viewports rather than render boxes that silently stop matching image pixels.
  Mobile, high-DPI and i18n are Phase 3 work, not Phase 1 claims.
- **Four synthetic archetypes**, not real products. Variety is limited by
  construction, and a model tuned to this look would be flattered.
- **Per-property intervals are wide at 30 pairs** — about ±11pp at the extremes and
  ±18pp at 50%. Do not read smaller differences as signal; the Wilson intervals in
  the report say the same thing.
- **The a11y oracle is not a grader for models.** It reads a privileged channel a VLM
  does not get; it bounds the task set, it does not compete on it.
- **The stimulus tabs expose `role=tab`/`aria-selected` but nothing switches panels.**
  That is deliberate for a static stimulus: every tab stays in the tab order so a
  keyboard user can inspect it, and no key handler pretends to do something it does
  not.
- **No human κ in Phase 1.** The audit harness samples 80 pairs and scores agreement;
  no ratings have been returned, so κ is unmeasured.

**Phase 2 — pinned frontier sweep.** Score three to five frontier multimodal models
through the provider-pinned runner (`allow_fallbacks: false`, `--max-usd 40`), publish
split pixel-versus-text accuracy, and keep every result in its own `reports/live`
bundle. No full-sweep model claim is made until it lands; the 40-pair live subset in
`reports/live-sample-nemotron/` is a smoke sample, not the sweep.

**Phase 3 — scale and κ.** Collect multi-rater annotations on the 80-pair audit sheet
for Cohen's κ calibration, then widen rendering to mobile viewports, additional
locales and RTL. Those are the three things standing between the harness and a
publishable dataset.

## Layout

```
twinsight/
  spec/       pydantic task schema; spec-only truth path
  generate/   parameter sweep and the eight twin mutators
  render/     Playwright renderer, measurement, token-driven HTML stimulus
  validate/   DOM truth, eight gates, three control arms, a11y oracle
  runner/     provider-pinned OpenRouter client, prompts, synthetic stand-ins
  score/      Wilson, McNemar, d'/criterion, 2x2 decomposition
  report/     failure map (md/csv/json), unpaired ablation, gallery
  audit/      stratified sampling, review sheet, Cohen's kappa, pass rule
tests/        unit + end-to-end, including runner chaos (429/502/malformed/budget)
datasets/     twinsight-v0.3: 240 pairs, dataset.json digest
reports/demo/ the committed offline bundle above
```

Requirements: Python 3.11+, `pip install -e .`, `playwright install chromium`. The
stimulus embeds its own font (Liberation Sans, SIL OFL 1.1) as a `file://` face so no
system font substitution can occur.

Licence: Apache-2.0. Third-party licences in `NOTICE`; data card in `DATA_CARD.md`.
