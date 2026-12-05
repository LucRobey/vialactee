# 2026-12-04 Music lab cycle: `bar_position` on the planned beats (M19)

> **Date:** 2026-12-04  
> **Session ID:** lab agent  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Repair `bar_position` after the beat promotion, asked by the owner ("then we'll take care of bar position").  
> **Status:** COMPLETED (run proposed; question to the owner)  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** none

---

## 1. Context & Motivation

* Production `bar_position` on the planned beats: 57.7 open, 62.0 check (65.9 before the beat promotion).
* Work list M19, taken as run `2026-12-04_bar_on_planned_beats`.

---

## 2. Changes Made

### Music lab
* **[NEW]** [`research/experiments/models/BarCount8AudioAnalyzer.py`](../research/experiments/models/BarCount8AudioAnalyzer.py): production plus an 8-state count (each position over two of our beats, evidence on even states), shown when `effective_bpm` / beat rate is between 0.4 and 0.6.
* **[NEW]** [`research/scoreboard/runs/2026-12-04_bar_on_planned_beats/`](../research/scoreboard/runs/2026-12-04_bar_on_planned_beats/): `PLAN.md`, `tune_bar.py`, `tune_bar8.py`, `moment.py`, `OPEN.md`, `CHECK.md`, `FINDINGS.md`, `PROPOSAL.md`, `TRACKS.md`, `TRACKS_bar_position.png`.
* **[NEW]** [`research/tests/test_candidate_bar_count8.py`](../research/tests/test_candidate_bar_count8.py): the switch, the reset, the evidence layout, the analyzer wiring.
* **[MODIFY]** `research/scoreboard/BACKLOG.md` (M19 proposed), `research/INBOX.md`.

---

## 3. Verification & Testing

* `cycle grade`: 65.3 (production 57.7), gate passed. `cycle check`: 71.5 (production 62.0), gate passed.
* `run_chart`: 8 songs move; Message In A Bottle -6, Sugar -0.2, the rest gain.
* `.venv/Scripts/python.exe -m pytest -q research/tests tests/governance` -> 284 passed, 165 subtests passed.
* `research.guard check music` -> OK.

---

## 4. Architecture Decisions & Trade-offs

* The switch reads the tempo judge rather than a fit of the evidence: the fit cannot tell 4 from 8 (the 8-count is the 4-count stretched).
* Production's 4-state count runs unchanged; the 8-state one runs beside it all the time, so switching costs nothing.

---

## 5. Pitfalls & Lessons Learned

* Even on the truth's own beats production's counter scores 70.4: the downbeat evidence, not the counter, is the ceiling.

---

## 6. Open Items & Next Steps

* [ ] Owner: promote or not.
* [ ] M20: the doubled slow songs' beats; `bpm` from the planner.
* [ ] Message In A Bottle halved by the judge (M14); Nobody Rules the Streets (47) unexplained.
* [ ] Better downbeat evidence for `bar_position`.
