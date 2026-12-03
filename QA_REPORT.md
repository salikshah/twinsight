# QA report — TwinSight final submission

Tree tested: commit `11ebcdf` (working tree clean before the run) plus this report.
Date: 2026-12-03. Interpreter: `python3` (3.11.2). Nothing was pushed, no linter was
installed, and no acceptance criterion was changed.

## Verdict

| Area | Result |
|---|---|
| `pytest` suite | 73 passed, exit 0 |
| Parse check (`compileall`) | exit 0 |
| Offline one-command demo | exit 0, 8 pipeline gates PASS, byte-identical rebuild |
| Parity regression gate | 37 checks PASS, exit 0 |
| Degraded regression gate | 7 of 42 FAIL, exit 1 — expected rejection, verified |
| Browser render (375 / 390 / 1280) | no overflow, no clipping, no overlap, no contrast failures |
| axe-core (WCAG 2.2 AA tags) | 0 violations at 375, 390 and 1280 |
| Demo stills (14 files) | all present, correct size, content matches the storyboard |

One blocker remains, and it is in the demo script rather than the code: the regression
gate command quoted in `docs/DEMO_STORYBOARD.md` cannot be run as written. Details in
**B1** below.

## Gates run

```
$ python3 -m pytest -q
........................................................................ [ 98%]
.                                                                        [100%]
73 passed in 7.96s
EXIT:0

$ python3 -m compileall -q twinsight tests
EXIT:0

$ python3 -m twinsight all --pairs 30 --synthetic blind --run-name demo
... rendered 480/480 pages, eight gates PASS, failure map -> reports/demo/failure_map.md
EXIT:0    (wall time 2m22s)

$ git status --porcelain | wc -l
0
```

The demo rebuild reproduces the committed dataset and report byte for byte — the
tracked tree was identical after the rebuild, so the fixed seed actually holds.

Regression gate, parity (the run the demo produces against the committed baseline):

```
$ python3 -m twinsight gate --run-name demo --dataset datasets/twinsight-v0.3 \
    --baseline baselines/main.json
gate passed: 37 checks within 3% tolerance -> reports/demo/gate.json
EXIT:0
```

## Degraded run: rejection is correct, not a defect

```
$ python3 -m twinsight gate --run-name degraded --dataset /tmp/twinsight-degraded \
    --baseline baselines/main.json
FAIL  dataset                      dataset digest changed: numbers are not comparable
FAIL  control_blank                coverage shrank 240 -> 96 pairs
FAIL  control_ocr                  coverage shrank 240 -> 96 pairs
FAIL  control_a11y                 coverage shrank 240 -> 96 pairs
FAIL  synthetic_blind              coverage shrank 240 -> 96 pairs
FAIL  synthetic_blind/affordance_state 0.233 -> 0.167
FAIL  synthetic_blind/modal_occlusion  0.300 -> 0.250
GATE FAILED: 7 of 42 checks -> reports/degraded/gate.json
EXIT:1
```

Each failure traces to the degraded input, not to the gate:

- Digests differ by construction: `fd25f1b81c1f8095705ba48fbdc6254f` (v0.3, 240 pairs)
  vs `c89bb6daac4e8013e323a3767066241b` (degraded, 12 pairs).
- Coverage `240 -> 96` is 12 pairs × 8 properties, reported once per arm. Correct.
- Two accuracy drops cross the 3 pp tolerance (−6.7 pp and −5.0 pp); every other
  property stays inside it. Correct.

The dataset-digest failure is also what makes the two accuracy rows advisory rather
than comparable, and the gate says so in the row text instead of silently scoring.

## Report numbers cross-checked

Every figure in `reports/SUBMISSION.html` and the stills matches
`reports/demo/failure_map.json`:

| Claim | Source values |
|---|---|
| overall 20% single-frame vs 10% paired | 47/240 vs 23/240 |
| affordance_state 50% vs 23% | 15/30 vs 7/30 |
| scroll_dependence 50% vs 23% | 15/30 vs 7/30 |
| modal_occlusion 43% vs 30% | 13/30 vs 9/30 |
| density_counting 13% vs 0% | 4/30 vs 0/30 |
| control_a11y 100% on 5 state properties | 150/150, `unable` on the other 3 |
| control_ocr 25% overall | 60/240 (label_swap 30/30, density_counting 30/30) |
| control_blank 0% | 0/240 |

## Browser and accessibility evidence

Three pages, three widths, measured in headless Chromium (`scrollWidth` vs
`clientWidth`, per-element box overflow, content taller than its clipped box, pairwise
text-box overlap, computed colour contrast against the effective background):

| Page | 375 | 390 | 1280 |
|---|---|---|---|
| `reports/SUBMISSION.html` | 0 overflow, 0 clipped, 0 overlap, 0 low contrast | same | same |
| `audit/review_sheet.html` | clean | clean | clean |
| `reports/demo/audit/review_sheet.html` | clean | clean | clean |

Zero page errors, zero console errors and zero failed requests on every pass (the
pages make no network requests at all). axe-core reported 0 violations and 17 passes
at 375, 390 and 1280 on the submission report, and 0 violations on both review sheets
at all three widths.

The contrast detector was validated against a planted control (`#333` on `#222`) which
it flags at 1.26:1, so the clean result is a measurement, not a blind spot.

## Demo stills

14 files in `docs/demo/shots/`, seven shots at 1280×900 and 390×844; shot 8 reuses
shot 1 by design.

| Shot | Storyboard claim | Observed in the still |
|---|---|---|
| 1 | item 1 of 80, Continue enabled left / disabled right | `1 / 80`, bright Continue on A, dim on B |
| 2 | item 51 of 80, modal over the primary action | `51 / 80`, dialog open, Continue dimmed behind the scrim; DOM truth records `covered: true, covered_by: "modal-wrap"` |
| 3 | item 11 of 80, 8 rows left, 10 right | `11 / 80`, A ends at row 8 (Umbrella), B at row 10 (Fabrikam) |
| 4 | control arms 100% / 25% / 0% | table reads 100%, 25%, 0% with the OCR callout |
| 5 | single-frame 20% vs 10%, overstated 10–27 pp | table reads 20/10, 50/23, 50/23, 43/30, 13/0, 10–27 pp |
| 6 | same pair, all three questions answered | three `Yes` buttons lit on item 1 |
| 7 | "Verify it in four minutes, no key" | section heading, one-command block, output list, live-run paragraph |

`shot-07-verify-1280x900.png` was checked specifically: heading, code block, bullet
list and Limits heading render correctly, the code block does not clip, and the
section it captures is the one shot 7 narrates. The phone stills are genuine 390×844
renders (single column, wrapped code block), not downscaled desktop captures.

## Findings

**B1 — the gate command in the storyboard is not runnable as written (blocker for the
demo, not for the code).**

`docs/DEMO_STORYBOARD.md` shot 7 says to run `python -m twinsight gate` and that it
"passes 37 checks". That exact command fails:

```
$ python3 -m twinsight gate
Traceback (most recent call last):
  ...
FileNotFoundError: [Errno 2] No such file or directory: 'runs/pilot/predictions.jsonl'
EXIT:1
```

Cause, in `twinsight/__main__.py`: `cmd_gate` reads `datasets/<ds>/tasks.jsonl` and
`runs/<run>/predictions.jsonl` (lines 122–130) before it checks whether `--baseline`
was supplied (line 142), and the default run name is `pilot` (line 316) — a scratch run
that no longer exists. So the documented command dies on missing files instead of
printing its own "provide --baseline" message, and it would need a run name and a
baseline even if the files existed.

Working replacement, verified above:

```
python -m twinsight gate --run-name demo --dataset datasets/twinsight-v0.3 \
    --baseline baselines/main.json
```

If shot 7 is recorded as written, the recording stops on a traceback. Not fixed here:
changing argument-validation order or defaults is a code change, and this pass was
scoped to verification.

**B2 — the report never prints a gate command (minor).** `reports/SUBMISSION.html`
describes the gate in prose ("37 checks, currently PASS") but gives no command, so a
judge reading the page cannot reproduce the gate claim without the README. One line in
the "Verify it in four minutes" section would close this.

**B3 — table words break mid-token on phones (minor).** At 375 and 390 px the control
table's `Reads` column splits words: `accessi / bility`, `visibl / e`. No overflow and
no axe violation, but it is the first table a judge reads on a phone, and it appears in
`shot-04-control-arms-390x844.png`. Cause: `table-layout: fixed` with a 27% column plus
`overflow-wrap: break-word` (`reports/SUBMISSION.html:59`, `:95`).

**B4 — "1 / 0 answer" in the review sheet reads like a counter (nit).** It is a
keyboard hint (`<kbd>1</kbd>/<kbd>0</kbd> answer`, `reports/demo/audit/review_sheet.html:104`),
but in shot 6 three answers are lit while the footer reads `1 / 0 answer`, which a
reader can mistake for a broken counter. Rewording to "keys 1/0 answer" would remove
the ambiguity.

Not a finding: the 10.32 px inline code tokens at phone width (`unable`,
`label_swap`, `density_counting`) are monospace code, pass axe, and stay legible.

## Not verified

- Live OpenRouter scoring — no API key here, so no model numbers were reproduced. The
  report labels every shipped number as synthetic, which matches what was verified.
- Human audit κ — no returned annotation sheets, so inter-rater agreement is unmeasured.
- `.venv/bin/python -m pytest` still reports `No module named pytest`; `python3` is the
  interpreter that has the test dependencies and is the one used throughout.
- No linter is installed in this image and `pyproject.toml` configures none; the parse
  check stands in for it. This is not a failed lint.

## Reproduce

```
python3 -m pytest -q
python3 -m compileall -q twinsight tests
python3 -m twinsight all --pairs 30 --synthetic blind --run-name demo
python3 -m twinsight gate --run-name demo --dataset datasets/twinsight-v0.3 \
    --baseline baselines/main.json
```

Expected: `73 passed` / exit 0, exit 0, exit 0 with eight gates PASS, and
`gate passed: 37 checks`.
