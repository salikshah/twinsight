# Submission status — TwinSight v0.3

Tree: `D:\Programs\Capy\workspace\worktrees\twinsight-cloud\repo`
Base commit: `ddcc5089920a357b3dd1bb4bca4a4288dcb2024e` ("Point shot 7 at the gate command that actually runs (B1)")
Working tree: `README.md`, `SUBMISSION.md`, `docs/DEMO_STORYBOARD.md` and `SUBMISSION_STATUS.md`
touched here (`STATUS` is untracked); 20 pre-existing modifications and `docker-compose.yml` untracked;
`D:\Programs\Capy\workspace\video\twinsight\SCRIPT.md` is outside this repo. Nothing staged, nothing
committed.

Bundle: `D:\Programs\Capy\workspace\worktrees\twinsight-cloud\twinsight.bundle`
Remote: `salikshah/twinsight` (`PRIVATE`, `main` @ `edacc82` pushed 4 Dec 2026 — ready to flip `PUBLIC` on submission day, 6 Dec 2026). Local commit on `main` holds the complete verified tree.

Interpreter here: `py -3` = Python 3.13.0 (`C:\Users\ABC\AppData\Local\Programs\Python\Python313\python.exe`).
The suite passes on 3.13.0 and on 3.11.2. The host interpreter does not have `imagehash`, so the parity gate
is verified from its committed artifact and from the cloud run, not re-executed here; the Docker image
installs the full dependency set.

## Completed in this pass

| Item | Change | Evidence |
|---|---|---|
| Docker appliance | `.dockerignore` and `Dockerfile` now carry `datasets/` and `baselines/`; new `docker-compose.yml` mounts `reports/`, `runs/`, `datasets/`, `baselines/` and defaults to the demo run | `docker compose run --rm twinsight all --pairs 30 --synthetic blind --run-name demo`; `docker build -t twinsight:ci .` asserts zero network and runs the suite in the image |
| Audit sheet | `twinsight/audit/sheet.py` moved to a white Dirgha-style UI (`#ffffff` / `#fbfaf7`), cobalt `#1f4fd8` selection/progress, `TARGET` monospace chip, `keys 1/0 answer` | `reports/demo/audit/review_sheet.html` rebuilt: accent defined at line 7, footer at line 141; **5,258,079 bytes** |
| Submission page | `reports/SUBMISSION.html` rebuilt as a pure-white Dirgha.ai editorial layout with a 240 / 8-of-8 / 37-of-37 / 73 KPI strip, inline SVG architecture diagram, inline SVG control-arm and overstatement charts, Docker Compose command, and `Evaluation Scope & Roadmap` | `reports/SUBMISSION.pdf` rebuilt (**213,644 bytes**, 16:52:32); `docs/demo/shots/` holds **14 stills** — seven at **1280×900**, seven at **390×844**; overflow checked at 375, 390 and 1280 px |
| Demo video | Animated 1920×1080 motion-graphics walkthrough (charts, Dual-Oracle flow, Base/Twin flip, OCR control bars, ablation chart, 37-check CI gate, Phase 1–3 roadmap) + verbatim VO subtitles synced to `heygen/heygen-voice-1-turbo:free` (`bram`) | `D:\Programs\Capy\workspace\video\twinsight\twinsight-demo-final.mp4` — **10,210,008 bytes**, **176.79 s = 2:56.79**, 1920×1080, 24 fps, H.264 + AAC; VO track **176.82 s**; verbatim SRT written alongside |
| Innodata Pitch Deck | Full 11-slide submission built directly inside the official `Innodata _ IDEA SUBMISSION.pptx` template with high-DPI charts, diagrams, Base/Twin renders, CI gate parity/degraded output, and Guidelines compliance | `reports/TwinSight_Innodata_Submission.pptx` & `reports/TwinSight_Innodata_Submission.pdf` (plus `D:\Projects\Public\TwinSight\TwinSight_Innodata_Submission.*`) |
| Cloud verification | `mlai cloud #2`: `validate` 8/8 PASS, `run` 1,920 predictions, `audit sample` 80 pairs with 0 invalid, `pytest` 73 passed, `gate` 37/37 PASS (cited; not re-executed here) | `reports/demo/gate.json` in this tree: `"status": "pass"`, `"counts": {"checks": 37, "failing": 0}`, `"integrity": {"n": 1920}`, digest `fd25f1b81c1f8095705ba48fbdc6254f` |

## Re-run here

| # | Step | Command | Result |
|---|---|---|---|
| 1 | Test suite | `py -3 -m pytest -q` | **73 passed, exit 0** (25.50 s) |
| 2 | Parse check | `py -3 -m compileall -q twinsight tests` | **exit 0**, no output |
| 3 | Parity gate | `py -3 -m twinsight gate --run-name demo --dataset datasets/twinsight-v0.3 --baseline baselines/main.json` | **not re-run**: `ModuleNotFoundError: No module named 'imagehash'` on the host. The committed `reports/demo/gate.json` records 37 checks, 0 failing, and the cloud run records 37/37 PASS |
| 4 | Lint | `ruff` | **not run**: no linter is configured in `pyproject.toml` and none is installed; the parse check is the substitute |

## Exact verification command

```
py -3 -m pytest -q && py -3 -m compileall -q twinsight tests
```

Observed on the shipping tree: `73 passed in 25.50s`; pytest exit 0; compileall exit 0 with no output.

## Open items

1. **Innodata Right of First Refusal (`B140` / `B149`):** **Accepted by Salik (4 Dec 2026)** — cleared for Track 2 submission on 6 Dec 2026.
2. **Remote & Public Flip Timing:** `salikshah/twinsight` (`PRIVATE`) holds the complete verified commit; flip `salikshah/twinsight` to `PUBLIC` on **6 Dec** right before submitting to Hack2Skill (`Prototype Submissions`, closes 6 Dec 23:59 IST).
3. **Gate reproducibility:** `runs/` is not shipped, so a fresh clone must run the demo before the 37-check parity gate can execute. The committed `gate.json` and `baselines/main.json` are the record.

## Reproduce

```
py -3 -m pytest -q
py -3 -m compileall -q twinsight tests
py -3 -m twinsight all --pairs 30 --synthetic blind --run-name demo
py -3 -m twinsight gate --run-name demo --dataset datasets/twinsight-v0.3 --baseline baselines/main.json
```

Expected: `73 passed` exit 0; exit 0; eight gates PASS with a byte-identical rebuild; `gate passed: 37
checks` exit 0.
