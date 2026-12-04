# [2026-12-04] Music lab cycle: bar position (M09)

> **Date:** 2026-12-04  
> **Session ID:** lab agent  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** One cycle of the music lab on work list M09: fill `bar_position` (and `beats_per_bar`).  
> **Status:** COMPLETED (run archived on a procedural point; question to the owner)  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** `vialactee-researcher`: nothing warns that every signal named with `cycle start --signal` must be produced for `cycle check` to pass; naming `beats_per_bar` and then leaving it empty made a passing candidate impossible to propose, and the run is frozen after the check.

---

## 1. Context & Motivation

* `/music-cycle` with no line named: M09 was the first `open` line of `research/scoreboard/BACKLOG.md` (M08 done).
* Both slots were empty in production. Truth: `beats[].bar_pos` (Beat This and BeatNet, graded where they agree) and
  `meter.beats_per_bar` (4 on all 20 songs).

---

## 2. Changes Made

### Music lab
* **[NEW]** [`research/experiments/models/BarPositionAudioAnalyzer.py`](../research/experiments/models/BarPositionAudioAnalyzer.py):
  counts production's beats in bars of four; a four-state tracker finds beat 1 from the snare rise (bands 8-31, beats
  2 and 4), the change of spectrum shape across the beat (beat 1 against 3) and the low-band rise, looking 5 s ahead
  at the beats the flywheel predicts; switches 3 ticks before the beat. `beats_per_bar` left empty (cannot be measured
  on 4/4-only truth). `reset()` added after the check (no effect on any graded number).
* **[NEW]** [`research/scoreboard/runs/2026-12-04_bar_position/`](../research/scoreboard/runs/2026-12-04_bar_position/):
  `PLAN.md`, `OPEN.md`, `CHECK.md`, `FINDINGS.md`, `TRACKS.md`, `TRACKS_bar_position.png`, `TRACKS_beats_per_bar.png`,
  `tune_bar.py` (offline replay and every variant), `candidate_as_graded.py`.
* **[NEW]** [`research/tests/test_candidate_bar_position.py`](../research/tests/test_candidate_bar_position.py): slot `None`
  before the speakers, values 0 to 4, counts 1-2-3-4 on a made-up rock pattern, empty after reset.
* **[MODIFY]** [`research/scoreboard/BACKLOG.md`](../research/scoreboard/BACKLOG.md): M09 done (archived, waiting for the
  owner); new line M17 (double-speed beats counted in 8).
* **[MODIFY]** [`research/OWNER_QUESTIONS.md`](../research/OWNER_QUESTIONS.md): may the candidate be promoted on this evidence?
* **[MODIFY]** `research/scoreboard/STATUS.md`, `research/INBOX.md`: rebuilt by the tools.

---

## 3. Verification & Testing

* **Grade (open tracks)**: `cycle grade` twice: `bar_position` 49.8 (offline replay 50.8), gate PASSED, every other signal unchanged.
* **Check (held-out tracks)**: `cycle check`: `bar_position` 65.9, gate PASSED; "target not worse than production: NO" only because `beats_per_bar` was a target and is empty.
* **Chart**: `run_chart` wrote `TRACKS_bar_position.png` (open mean 49.8, check mean 65.9; before: empty).
* **Command**: `.venv/Scripts/python.exe -m pytest -q research/tests tests/governance` → `277 passed, 165 subtests passed`.
* **Guard**: `.venv/Scripts/python.exe -m research.guard check music` → OK.

---

## 4. Architecture Decisions & Trade-offs

* Count production's beats rather than build a new beat grid: the beats stay as they are (owner, 2026-12-04: the beats matter most).
* Hand rule over a learned 32-band template: the template scored 43 against 50.8, tested song by song left out.
* `beats_per_bar` not filled: a constant 4 would score 100 and say nothing, and the procedure forbids a guess.

---

## 5. Pitfalls & Lessons Learned

* Name only the signals the candidate fills when opening a run (see Skill Friction).
* The truth's own count jumps (8 times in Message In A Bottle), so no fixed count can reach 100.
* PC timing of the listener step is noise at this scale (+45% then -45% between two grades of nearly the same code).

---

## 6. Open Items & Next Steps

* [ ] Owner: promote `BarPositionAudioAnalyzer` on this evidence, or ask for a new run (`research/OWNER_QUESTIONS.md`).
* [ ] M17: count 8 of our beats per bar where production's beats run at double speed.
* [ ] Raspberry Pi cost not measured.
