# Enterprise Readiness & Evaluation Governance

TwinSight is architected to gate vision-language UI models inside CI/CD pipelines with
deterministic rendering, provenance separation, budget ceilings, and human calibration.

---

## Enterprise Controls Implemented

| Capability | Module / Enforcement | Purpose |
| :--- | :--- | :--- |
| **Synthetic vs. Live Provenance Gate** | `twinsight/gate.py`, `baselines/*.json` | Hard-fails CI (`EXIT 1`) if synthetic runs are compared against live model baselines, preventing accidental inflation or mislabelled leaderboards. |
| **Provider-Pinned Budgeted Inference** | `twinsight/runner/client.py` (`allow_fallbacks: false`, `--max-usd`, cache key isolation on provider pin and `--max-tokens`) | Prevents silent upstream routing drift across inference vendors and enforces hard spend caps with zero key logging. |
| **Dual-Oracle + CDP Integrity Gate** | `twinsight/validate/{truth_dom,truth_spec,suite}.py`, `twinsight/render/browser.py` (`DOM.getBoxModel`) | Requires independent agreement across DOM hit-testing, independent CDP box models, Accessibility trees, and spec logic, verified by `M1`–`M5` fault-injection checks. |
| **Reproducible Zero-Network Appliance** | `Dockerfile`, `docker-compose.yml`, bundled Liberation Sans fonts | Eliminates font/OS render variance across local workstations and Linux CI runners; aborts all external page requests during screenshot generation. |
| **Multi-Rater Audit Calibration** | `twinsight/audit/{sample,sheet,score}.py`, `tests/test_audit_calibration.py` | Samples stratified audit sheets for offline human Q1–Q3 verification with Cohen's kappa agreement and minimum `clean_render_rate` gating. |
| **Reproducible Pipeline Telemetry** | `scripts/bench_pipeline.py` -> [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) | Publishes repeatable stage-by-stage latency/throughput measurements (`reports/benchmarks.json`). |

---

## CI Exit Guarantees

`python -m twinsight gate` exits non-zero whenever any of the following conditions occur:
- Dataset digest drift against the locked baseline (`17a22379` for `twinsight-v0.3`).
- Mixed synthetic and real-model provenance within a comparison.
- Coverage shrinkage across properties or control arms.
- Accuracy drop exceeding tolerance (`3 pp`) on pixel-decided or paired tasks.
- Unparseable response spike or corrupted manifest signature.
