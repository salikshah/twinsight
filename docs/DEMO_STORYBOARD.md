# TwinSight — demo storyboard

A ~2:50 screen recording anyone can follow, including a judge who has never run a
benchmark. It opens on the idea, not on setup. Eight shots (shot 8 returns to the
report page captured for shot 7), fourteen stills.

- **Who it is for:** an Innodata judge (or engineer) watching once, with no key and no
  prior context.
- **The one job:** make the paired render + accessibility oracle understandable in the
  first 40 seconds, then prove it with three measured results.
- **Mood:** precise, unhurried, evidence-first.
- **What a viewer remembers:** two pictures of the same screen, one button flipped, and
  a machine that reads the DOM scoring 100% where pixels-only models fail.

## Before you record

1. From the repo root run once (about 4 minutes, no key, no network):
   `python -m twinsight all --pairs 30 --synthetic blind --run-name demo`
2. Open `reports/demo/audit/review_sheet.html` in Chrome at 1280×900, zoom 100%.
3. Open `reports/SUBMISSION.html` in a second tab at 1280×900.
4. Record the browser window (not the desktop), 30 fps, mic on. Move the mouse only
   when the shot says so; move the highlight with `j` / `k` in the audit sheet.
5. Every still here has a 1280×900 and a 390×844 version in `docs/demo/shots/`. Use the
   wide one for the recording; the phone one is the proof it survives a phone, not a
   mockup.

All numbers below are from the committed offline run. They are **synthetic stand-ins,
not model results**, and the narration says so — never present them as a VLM score.

---

## Shot 1 — 0:00–0:20 · The trick

- **On screen:** `docs/demo/shots/shot-01-pair-1280x900.png` — audit sheet, item 1 of 80,
  panel A beside panel B.
- **Say:** "Both of these are the same screen. Same layout, same labels, same colours —
  one thing differs. On the left the Continue button is enabled and bright; on the right
  it is disabled and dim. Every item in TwinSight is a pair like this: two renders of one
  application with exactly one semantic property flipped by the generator."
- **Notice:** you cannot tell which is right without answering the task, and the answer
  flips between the two frames. Naming the state, not describing the picture, is the
  whole benchmark.

## Shot 2 — 0:20–0:36 · It is not just buttons

- **On screen:** `docs/demo/shots/shot-02-occlusion-1280x900.png` — item 51 of 80, a
  modal covering the primary action.
- **Say:** "Same idea, harder property: a dialog is covering the button. The question is
  whether the action is reachable right now. The answer is in the accessibility tree —
  `aria-hidden`, focus order, hit-testing — not in the pixels you can see."
- **Notice:** the pair covers eight properties: affordance, focus, selection, modal
  occlusion, duplicate labels, label swap, scroll dependence, density counting.

## Shot 3 — 0:36–0:58 · The shortcut we found, and did not hide

- **On screen:** `docs/demo/shots/shot-03-density-counting-1280x900.png` — item 11 of 80,
  the same table rendered with 8 rows on the left and 10 on the right.
- **Say:** "This is the row-count task. The change is real: eight rows become ten. But
  look at the numbers down the left edge — a text-only reader can just read the last
  ordinal and answer. So we ran that arm. `control_ocr`, which sees the text layer and
  no pixels, scores 100% on `density_counting` and 100% on `label_swap`, 25% overall.
  Those two properties are published as text-variant, and accuracy on them is always
  quoted split. A benchmark that hides its shortcut is not a benchmark."
- **Notice:** the flip is visible in one glance; the point is that the *model* must not
  get full credit for reading a number.

## Shot 4 — 0:58–1:22 · What the controls prove

- **On screen:** `docs/demo/shots/shot-04-control-arms-1280x900.png` — "What the controls
  prove" table in `reports/SUBMISSION.html`.
- **Say:** "Three arms with no pixels, no image model and no judgement call, on the same
  240 pairs. `control_a11y` reads the accessibility tree and scores 100% on the five
  state properties, and returns `unable` — not a guess — on the three pixel properties.
  `control_ocr` gets 25%, only the two text properties. `control_blank` gets 0%, so the
  scoring gives nothing away. That is the oracle: where a pixels-only model fails and
  the tree succeeds, the failure is reading state, not seeing."
- **Notice:** 100% / 25% / 0% — three very different arms, each pre-registered and
  fingerprint-checked.

## Shot 5 — 1:22–1:46 · One frame is not enough

- **On screen:** `docs/demo/shots/shot-05-single-frame-1280x900.png` — "Why one frame is
  not enough" table.
- **Say:** "A single-frame evaluator only ever sees the base frame. Re-scoring the same
  predictions frame by frame is an exact measurement, not a simulation. The blind
  stand-in scores 20% that way and 10% on the pair — the benchmark already halves the
  score. On `affordance_state` it is 50% versus 23%. A vendor shipping a harness that
  sees one screenshot gets a number twice as good as reality."
- **Notice:** every row is overstated by 10–27 points. This is the unpaired ablation that
  makes the pairing a requirement, not a style choice.

## Shot 6 — 1:46–2:06 · The sheet is real, and auditable

- **On screen:** `docs/demo/shots/shot-06-audit-answers-1280x900.png` — the same pair with
  Q1, Q2 and Q3 answered Yes, defect `NONE`.
- **Say:** "Every pair ships with an audit sheet: eighty pairs, eight per property, three
  questions — same screen, unambiguous difference, one matching target — plus a defect
  code. Answers export as JSON and the scorer gates on agreement at 0.85. I filled three
  in to show the flow; the full human audit is still open and the data card says so."
- **Notice:** the sheet is the human gate on the labels, not decoration. `j`/`k` move,
  `1`/`0` answer, `e` exports.

## Shot 7 — 2:06–2:26 · It can block a merge

- **On screen:** `docs/demo/shots/shot-07-verify-1280x900.png` — "Verify it in four
  minutes, no key" in `reports/SUBMISSION.html`.
- **Say:** "One command rebuilds everything offline: eight pipeline gates — byte-identical
  re-render, zero network, flip assertions, injected-corruption catches — then the
  report. And a regression gate:
  `python3 -m twinsight gate --run-name demo --dataset datasets/twinsight-v0.3 --baseline baselines/main.json`
  compares a run to the committed baseline at 3 percentage points. Right now it passes
  37 checks. Point it at
  a smaller or worse run and it fails: dataset digest changed, coverage 240 down to 96,
  accuracy beyond tolerance. That is the product — a CI-blocking regression gate for UI
  agents, not a leaderboard."
- **Notice:** the gate fails loudly instead of printing a nicer report.

## Shot 8 — 2:26–2:50 · Scope & roadmap

- **On screen:** `docs/demo/shots/shot-07-verify-1280x900.png` — the report page, with the
  "Evaluation Scope & Roadmap" panel in frame.
- **Say:** "Phase 1 is complete and reproducible offline: 240 pairs, eight pipeline
  gates, a 37-check regression gate, 73 tests, and a Docker appliance that runs the whole
  suite without a key. Phase 2 is a pinned sweep of three to five frontier VLMs, scored
  with the same controls and a hard budget ceiling. Phase 3 adds multi-rater κ on the
  80-pair audit sheet, then mobile viewports and RTL. Every number here is a synthetic
  baseline until that sweep lands — and the scope sits on the page next to the evidence,
  not in a footnote."
- **Notice:** the roadmap names the next three deliverables, and the synthetic label
  stays attached to every Phase 1 figure.

---

## If the judge only has 60 seconds

Play shot 1 (0:00–0:20), shot 4 (0:58–1:22) and shot 5 (1:22–1:46). That is the
insight, the oracle, and the ablation — the three claims the submission rests on.

## Recording checklist

- [ ] Run the pipeline before recording; the sheet and report must be from this run.
- [ ] Say "synthetic stand-in" whenever a number appears.
- [ ] Do not say "humans verified the labels" — the audit harness exists, the audit does
      not.
- [ ] Captions: add the shot number at each cut; the stills are named to match.
- [ ] Export 1080p; the 390×844 stills are for the write-up, not the video.
