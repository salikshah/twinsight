# TwinSight has moved to Savvy

**Dated: 28 December 2026.** This repository is frozen. TwinSight now lives in
[`Dirgha-AI/savvy`](https://github.com/Dirgha-AI/savvy) as the **`savvy-twinsight`**
package, and its counterfactual regression gate runs directly in Savvy's CI.

## New home

- **Repository:** [`Dirgha-AI/savvy`](https://github.com/Dirgha-AI/savvy)
- **Package path:** [`packages/savvy-twinsight/`](https://github.com/Dirgha-AI/savvy/tree/main/packages/savvy-twinsight)
- **Package docs:** [`packages/savvy-twinsight/README.md`](https://github.com/Dirgha-AI/savvy/blob/main/packages/savvy-twinsight/README.md)
- **Provenance:** [`packages/savvy-twinsight/PROVENANCE.md`](https://github.com/Dirgha-AI/savvy/blob/main/packages/savvy-twinsight/PROVENANCE.md) (source commit `a2bbc03f27c718c6ca9c80ce7f17f18247e8d8df`)

## Package name

| | |
|---|---|
| Distribution | `savvy-twinsight` (source-installable; not yet published to PyPI) |
| Import module | `twinsight` (unchanged) |
| CLI | `twinsight` (unchanged: `twinsight gate`, `twinsight run`, `twinsight certify`, `twinsight manifest`, `twinsight verify-manifest`, …) |
| Savvy facade | `savvy evaluate-pair` — scores one counterfactual pair and emits bounded evidence |
| Signed outcomes | `twinsight certify --format evaluation-verdict` emits the integer-only `EVALUATION_VERDICT` envelope for Lokahi's witness adapter |

## Migration note

1. **Install from Savvy.** From a clone of `Dirgha-AI/savvy`:

   ```bash
   pip install -e "packages/savvy-twinsight[dev,render,clinical,sign]"
   ```

   The base install depends on `pydantic` only; rendering (`playwright`, `pillow`,
   `numpy`, `imagehash`), provider calls (`openai`), clinical research and Ed25519
   signing (`cryptography`) are explicit extras.

2. **Commands keep working.** `twinsight gate`, `twinsight run`, `twinsight certify`,
   `twinsight audit`, `twinsight report`, `twinsight build`, `twinsight validate` and
   `python -m twinsight` are unchanged. Run them from
   `packages/savvy-twinsight/` (or pass `--dataset` / `--baseline` paths).

3. **Dataset, baselines and reports moved with the package.** `datasets/twinsight-v0.3/`
   (digest `17a22379557792549c010551a00eb363`) now carries a per-file SHA-256
   `MANIFEST.json`; verify it with `twinsight verify-manifest --dataset datasets/twinsight-v0.3`.
   The synthetic and live replay baselines are in `baselines/`; the recorded live
   evaluation is in `reports/live-benchmark/`.

4. **CI moved.** Savvy CI runs a `twinsight` job (Python 3.11 and 3.12) and a `gate`
   job that runs the 37 synthetic checks, the 28 live replay checks and a negative
   fixture that must exit 1.

5. **Security cleanup.** The runner no longer reads a local credential store
   (`OPENROUTER_API_KEY` or an explicit key only), and the committed demo audit key
   (`reports/demo/audit/audit_key.json`) was removed from the new home.

6. **What stays here.** This repository keeps its history, issues and the original
   submission material (deck/PDF/PPTX) as a read-only reference. It is not archived
   yet; no further changes are planned here.

## Licence

Apache-2.0. See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).
