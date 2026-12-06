<!-- Hero banner slot: add your generated 16:9 banner image here, e.g. <p align="center"><img src="assets/twinsight-banner.png" alt="TwinSight — Counterfactual Visual UI Evaluation" width="100%" /></p> -->

<h1 align="center">TwinSight</h1>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache_2.0-blue.svg" alt="License: Apache 2.0"></a>
  <a href="https://youtu.be/0Ivc_Ty87Xg"><img src="https://img.shields.io/badge/Demo_Video-YouTube-red.svg" alt="TwinSight Demo Video"></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-blue.svg" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/Oracle-DOM_%2B_CDP_%2B_Spec-teal.svg" alt="Dual DOM + CDP + Spec Oracle">
  <img src="https://img.shields.io/badge/CI_Gate-37_Offline_%2B_28_Live_Checks-green.svg" alt="CI Gate">
</p>

<p align="center">
  <strong>Counterfactual UI-agent evaluation: render the same web screen twice, flip one semantic property, and measure whether vision models actually read the interface or guess from priors.</strong>
</p>

<p align="center">
  An item counts only when the model gets <em>both</em> frames right—exposing blind spots hidden behind 100% single-frame scores.<br/>
  <strong><a href="https://youtu.be/0Ivc_Ty87Xg">Watch Demo Video (2m 08s)</a></strong> · <strong><a href="reports/TwinSight_Innodata_Submission.pdf">Submission Deck (PDF)</a></strong> · <strong><a href="SUBMISSION.md">Technical Report</a></strong><br/>
  Compatible with <strong>OpenRouter VLMs</strong> · <strong>Playwright Chromium</strong> · <strong>Chrome DevTools Protocol</strong> · <strong>Accessibility Trees</strong> · <strong>Docker</strong>
</p>

---

## Why TwinSight?

Standard GUI benchmarks hand a vision-language model one screenshot and one question, such as *"Is Continue enabled?"* Two structural flaws distort those leaderboards:

1. **Prior guessing scores high for free.** Most production buttons are enabled. Guessing `"yes"` scores `50%` on a single-frame split without inspecting a pixel. TwinSight requires both frames of a counterfactual pair (`Base` and `Twin`) to be answered correctly, dropping a blind stand-in from `50%` single-frame to `23%` paired on `affordance_state` (`-27 pp`, `-10 pp` overall).
2. **High single-frame averages hide specific visual failures.** On a live 40-pair evaluation across three OpenRouter vision endpoints (`$0.00` free-tier spend, `240/240` calls served), both Nvidia Nemotron models scored `100%` on Base frames alone—yet paired evaluation revealed `0%` on `affordance_state` for `nvidia/nemotron-3.5-super-vl:free` (`-15 pp` overall) and `40%` on `scroll_dependence` for `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` (`-12 pp` overall).
3. **Manual labels decay and text leaks answers.** Row indices let text/OCR shortcuts answer counting tasks (`control_ocr = 100%` on `density_counting` and `label_swap`) without looking at the layout. TwinSight proves ground truth programmatically from DOM + CDP geometry + declarative spec logic, and separates text-solvable tasks from pixel-decided tasks.

---

## Verified Benchmark & Control Results

### Live Multi-Model VLM Evaluation (`synthetic: false`, 40 Stratified Pairs/Model)

Every prediction below was served over pinned OpenRouter `:free` endpoints (`allow_fallbacks: false`, `240/240` calls completed, `28/28` regression checks PASS in `reports/live-benchmark/`):

| Model | Base Acc (1-Frame) | Twin Acc | Paired (Grounded) | Largest Exposed Blind Spot (Unpaired -> Paired) |
| :--- | :--- | :--- | :--- | :--- |
| **`nvidia/nemotron-3.5-super-vl:free`** | `100%` (`91%–100%`) | `85%` (`71%–93%`) | **`85%`** (`71%–93%`) | `affordance_state`: **`100% -> 0%`** (`-100 pp`); `modal_occlusion`: `100% -> 80%` |
| **`nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free`** | `100%` (`91%–100%`) | `88%` (`74%–95%`) | **`88%`** (`74%–95%`) | `scroll_dependence`: **`100% -> 40%`** (`-60 pp`); `affordance_state` / `modal_occlusion`: `100% -> 80%` |
| **`particle-ai/particle-1:free`** | `98%` (`87%–100%`) | `100%` (`91%–100%`) | **`98%`** (`87%–100%`) | `focus_state`: `80%` (`4/5`) |

*(See [`reports/live-benchmark/failure_map.md`](reports/live-benchmark/failure_map.md) for McNemar tests, Wilson CIs, and full exclusion disclosure for rate-limited Gemma endpoints.)*

### Zero-Model Control Arms (`synthetic: true`, 240 Pairs / 480 Renders)

| Control Arm | Input Signal | Overall Acc | Pixel-Decided Tasks | Text-Variant Tasks | What It Proves |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`control_blank`** | Neither image nor text | `0%` | `0%` | `0%` | Zero ground-truth leakage across Base/Twin labels |
| **`control_ocr`** | Visible text tokens only | `25%` | `0%` | `100%` (`density_counting`, `label_swap`) | Proves why text-variant properties are isolated and reported separately |
| **`control_a11y`** | Browser Accessibility Tree | `62.5%` | `100%` on 5 state props; `unable` on 3 pixel props | `100%` | Establishes structural ceiling vs pixel-only tasks (`modal_occlusion`, `scroll_dependence`, `density_counting`) |

---

## Quickstart

### Option A — Full offline pipeline & CI gates (Python 3.11+, `$0` spend)

```bash
pip install -e ".[dev]"
playwright install chromium

# Run full offline suite (render 240 pairs + 8/8 validation gates + controls + audit sheet)
python -m twinsight all --pairs 30 --synthetic blind --run-name demo

# Run the regression gates and full test suite
python -m twinsight gate --run-name demo --dataset datasets/twinsight-v0.3 --baseline baselines/main.json
python -m twinsight gate --run-name live-benchmark --dataset datasets/twinsight-v0.3 --baseline baselines/live.json
python -m pytest -q
```

### Option B — Reproducible Docker appliance (Linux Chromium)

```bash
docker build -t twinsight:ci .
docker run --rm --entrypoint python twinsight:ci -m pytest -q
docker run --rm -v "$PWD/out:/app/reports" twinsight:ci \
  gate --run-name demo --dataset datasets/twinsight-v0.3 --baseline baselines/main.json
```

### Option C — Run a live VLM sweep via OpenRouter (`$OPENROUTER_API_KEY`)

```bash
export OPENROUTER_API_KEY=sk-or-...
python -m twinsight run --run-name live --preset free-vlm --limit 5 --max-tokens 1024
python -m twinsight report --run-name live
```

---

## Technical Architecture & Diagrams

### Counterfactual Verification Flow

<p align="center">
  <img src="docs/assets/twinsight-oracle-flow.svg" alt="TwinSight dual-oracle generation and paired grading flow" width="100%" />
</p>

### Single-Frame Inflation vs. Counterfactual Accuracy

<p align="center">
  <img src="docs/assets/twinsight-findings.svg" alt="TwinSight live VLM paired drop and zero-model controls" width="100%" />
</p>

<details>
<summary>Text flowchart &amp; regression gate states (Mermaid)</summary>

```mermaid
flowchart LR
    SP["Declarative JSON UI Spec<br/>4 Archetypes · 8 Semantic Properties"] --> GEN["Counterfactual Factory<br/>offset OR SHA-256 hashed seed"]
    GEN --> B["Base Variant Render<br/>Playwright 1280x720 · No Net"]
    GEN --> T["Twin Variant Render<br/>1 Property Flipped"]
    B --> OR["Dual-Oracle + CDP Cross-Check<br/>DOM hit-test · CDP DOM.getBoxModel · truth_spec"]
    T --> OR
    OR -->|"Must agree + flip Base -> Twin"| M["8 Pipeline Gates &amp; M1–M5 Fault Suite"]
    M --> CTRL["3 Zero-Model Control Arms<br/>blank · ocr · a11y"]
    M --> RUN["Provider-Pinned VLM Runner<br/>allow_fallbacks: false · max-usd cap"]
    CTRL --> SC["Paired vs Single-Frame Scorer<br/>Failure Map · Audit Sheet · 2x2 Bias"]
    RUN --> SC
```

```mermaid
stateDiagram-v2
    [*] --> ValidatePair: Candidate Base + Twin
    ValidatePair --> Rejected: Spec lies to DOM (M1) OR Bounding boxes drift on CDP (M2)
    ValidatePair --> Rejected: Disabled control hidden (M3) OR No answer flip (M4)
    ValidatePair --> Rejected: Occlusion hit-test mismatch (M5) OR Unintended network request
    ValidatePair --> VerifiedDataset: 8/8 Gates Pass (pHash &gt; 0, CDP max delta 0.0px)
    VerifiedDataset --> GateCheck: Run twinsight gate
    GateCheck --> Exit0: Digest matches · Provenance separated · Coverage intact · Drift &lt;= 3pp
    GateCheck --> Exit1: Synthetic/real mixed · Coverage shrink · Drift &gt; 3pp
```

</details>

### Core Engineering Mechanisms

- **Independent CDP Box Verification (`twinsight/render/browser.py`):** Captures `DOM.getBoxModel` layout boxes via Chrome DevTools Protocol independently of injected JavaScript `getBoundingClientRect()`, verified across pairs with `max_delta = 0.0px`.
- **Non-Overlapping Deterministic Seeding (`--seed-mode hashed`):** Domain-separated SHA-256 seeding (`derive_seed(master_seed, property, index)`) eliminates index collisions across split sizes while preserving `--seed-mode offset` for exact `twinsight-v0.3` digest (`17a22379`) parity.
- **M1–M5 Fault Injection (`twinsight/validate/suite.py`):** Every release tests intentional pipeline corruptions—lying specs (`M1`), bounding box skew (`M2`), invisible disabled states (`M3`), unflipped no-op twins (`M4`), and false occlusion (`M5`)—to prove the oracle fails closed.

### Measured Pipeline Throughput (`docs/BENCHMARKS.md`)

Measured on CPU via `scripts/bench_pipeline.py` (`--pairs 2`, `16` pairs / `32` renders, recorded in [`reports/benchmarks.json`](reports/benchmarks.json) and [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md)):

| Stage | Throughput (median) | Notes |
| :--- | :--- | :--- |
| **Spec & Pair Generation (`build_pairs`)** | `2,918.1 pairs/s` | `5.48 ms` per 16-pair call (`11` repeats) |
| **Headless Chromium Render (`Renderer.render`)** | `0.754 renders/s` | `p50 1,242.7 ms`, `p95 1,930.0 ms` (incl. DOM + CDP box extract) |
| **Dual-Oracle Validation (`truth_dom` + `truth_spec`)** | `43,273.3 pairs/s` | `0.75 ms` single-pass over 32 rendered DOMs |
| **Pairwise pHash16 Separation Check** | `11.86 pairs/s` | Median pHash16 distance `59`, median changed pixels `0.77%`, `0` identical pairs |
| **Failure Map & Integrity Gate (`gate.compare` / `score_all`)** | `32,779.0 pred/s` / `59,178.6 checks/s` | Zero-cost CI regression validation |

---

## Documentation Index

- [`AGENTS.md`](AGENTS.md) — Coding-agent guide: module map, scientific invariants, and verification gates
- [`SUBMISSION.md`](SUBMISSION.md) — Concise technical report and evaluation findings
- [`DATA_CARD.md`](DATA_CARD.md) — Dataset schema, counterfactual properties, digest, and provenance split
- [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) — Stage-by-stage timing & throughput measurements
- [`docs/ENTERPRISE_READINESS.md`](docs/ENTERPRISE_READINESS.md) — Provider pinning, budget caps, CI gating, and audit governance
- [`reports/live-benchmark/failure_map.md`](reports/live-benchmark/failure_map.md) — Full 40-pair comparative live VLM evaluation
- [`CHANGELOG.md`](CHANGELOG.md) — Versioned engineering changes

---

## License

Licensed under the [Apache License 2.0](LICENSE). See [NOTICE](NOTICE).
