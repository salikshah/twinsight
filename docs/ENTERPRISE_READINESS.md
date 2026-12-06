# Enterprise CI & Procurement Readiness — TwinSight

This document summarizes how **TwinSight** integrates into enterprise VLM / UI-agent release engineering pipelines, separating **implemented and verified guarantees** from **customer deployment prerequisites**.

---

## 1. Enterprise Release-Gating Capabilities Implemented Today

| Control | Implementation | Operational Guarantee |
| :--- | :--- | :--- |
| **Dual-Oracle Ground Truth** | `twinsight/validate/truth_dom.py` + `twinsight/spec/truth_spec.py`, unified via `pipeline.validate_spec_dom` / `validate_pair` | Pairs ship only when measured DOM geometry/computed style agrees with spec logic and flips cleanly on mutation (`M1_SPEC_LIE` & `M4_NOOP_TWIN` verified under pytest). |
| **Independent Browser Box Check** | `twinsight/render/browser.py` CDP `DOM.querySelector` + `DOM.getBoxModel` (`cdp_boxes`, `bbox_agreement`) | Every render cross-checks injected JS bounding boxes against browser compositor boxes (`M2_BBOX_REMEASURE` fails closed if JS DOM & CDP disagree or fail to move). |
| **Zero-Leakage Dataset Splitting** | `twinsight/generate/factory.py` `derive_seed` SHA-256 `(master_seed, prop, index)` via `--seed-mode hashed` | Distinct master seeds share zero base templates across splits (`test_seed_independence.py`), allowing rotating quarterly regression suites while preserving `seed_mode="offset"` for `v0.3` digest reproducibility. |
| **Provenance & Drift Integrity Gate** | `twinsight/gate.py` (`compare`, per-engine worst-case integrity) | Fails CI builds (`exit 1`) on dataset digest drift, >3pp regression vs baseline, synthetic-vs-live mixing (`baselines/main.json` vs `baselines/live.json`), serving-model substitution, missing token usage, or unparseable/error spikes. |
| **Zero-Network Sealed Stimulus** | Playwright route abort + bundled SIL OFL Liberation Sans font (`Dockerfile` on pinned `v1.65.3-noble`) | Every rendered page asserts zero HTTP(S) egress; no customer UI or live SaaS credentials required at evaluation time. |
| **Provider-Pinned Budgeted Inference** | `twinsight/runner/client.py` (`allow_fallbacks: false`, `--max-usd`, cache isolation by budget/pin, OpenCode/env key lookup) | Prevents silent upstream routing changes across vendors and enforces hard spend ceilings without committing or logging secrets. |

---

## 2. Verified Live Multi-Model Baseline Separation

Live VLM evaluations are strictly isolated from synthetic demo baselines:

- **Synthetic Demo Baseline (`baselines/main.json`, `reports/demo/`):** Deterministic built-in stand-ins + control arms (`blank` 0%, `ocr` 25%, `a11y` 62.5%) — verifies the CI pipeline and controls offline (`37/37` gate checks PASS).
- **Live Free-VLM Comparative Baseline (`baselines/live.json`, `reports/live-benchmark/`):** `240/240` live OpenRouter calls (`40` stratified pairs/model x `3` serving `:free` models: `nvidia/nemotron-3.5-super-vl:free` 85%, `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` 88%, `particle-ai/particle-1:free` 98%) with zero fallback drift (`28/28` gate checks PASS). Unpaired scoring overstates accuracy by up to `+15pp` on `nvidia/nemotron-3.5-super-vl:free` and `+12pp` on `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free`.

---

## 3. Enterprise Pilot Prerequisites

1. **Human Audit Sign-Off:** Collect independent ratings via `twinsight audit sample` / `score` (`clean_render_rate >= 0.9875`, human-oracle κ, and dual-rater `kappa_irr >= 0.80`) — calibration code is tested (`test_audit_calibration.py`), field ratings await customer pilot raters.
2. **Custom App Coverage:** Extend the four synthetic archetypes (`form`, `dashboard`, `table`, `modal`) with customer-specific Playwright adapters and internal design tokens inside private VPC runners.
3. **Full Paid Frontier Sweep & Multi-Viewport:** Run `--limit` omitted (all 240 pairs × paid frontier endpoints under enterprise OpenRouter/VPC billing) and extend beyond `1280x720` LTR once target customer viewports/locales are scoped.
