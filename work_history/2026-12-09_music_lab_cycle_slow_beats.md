# 2026-12-09 Music lab cycle: every other beat on the doubled slow songs (M20)

> **Date:** 2026-12-09  
> **Session ID:** `lab agent`  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Run one music lab cycle on work list line M20 (`beat` on the slow songs heard at double speed), chosen by the owner.  
> **Status:** COMPLETED  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** none

---

## 1. Context & Motivation

* After the M16 cycle gained under a point, the owner chose M20: "M20, slow songs".
* Runs `2026-12-04_beat_lookahead` (finding 6), `2026-12-04_octave_backbeat` (M15) and `2026-12-08_bpm_harmonic_rhythm`
  (M14) were read first.

---

## 2. Changes Made

### Music lab
* **[NEW]** [`research/experiments/models/HalfBeatAudioAnalyzer.py`](../research/experiments/models/HalfBeatAudioAnalyzer.py):
  production's planner, committing every other beat while the octave judge's "half" holds over 15 s and the beats run at
  140 BPM or more; the half kept is the one with more high-band rise.
* **[NEW]** [`research/scoreboard/runs/2026-12-09_slow_beats/`](../research/scoreboard/runs/2026-12-09_slow_beats/):
  PLAN, OPEN, CHECK, FINDINGS, PROPOSAL, TRACKS chart, `tune_slow.py`, `bench.py` and outputs.
* **[NEW]** [`research/tests/test_candidate_half_beat.py`](../research/tests/test_candidate_half_beat.py).
* **[MODIFY]** [`research/scoreboard/BACKLOG.md`](../research/scoreboard/BACKLOG.md): M20 proposed.

---

## 3. Verification & Testing

* **Grade**: `beat` 90.3 -> 93.6 on the open tracks (replay 93.6, song for song), gate passed, `bar_position` 65.3 -> 68.0.
* **Check**: 90.7 -> 94.9 on the check tracks, gate passed, `bar_position` 71.5 -> 71.9.
* **Command**: `.venv/Scripts/python.exe -m pytest -q research/tests tests/governance`
  * **Result**: 304 passed.
* **Guard**: `research.guard check music` OK.
* **Cost**: `bench.py` one after the other: 0.65-0.72 ms production, 0.73-0.74 ms candidate per step on the PC.

---

## 4. Architecture Decisions & Trade-offs

* **High bands pick the half**, not loudness: on Sucker for Pain the 808 kicks fall on the wrong half.
* **No bass veto**: it would spare Piece of My Heart (+0.8 offline) but needs a second spectrum per tick; left to M21.
* **Halving inside the planner's queue**, so `bar_position` sees the played beats and counts them in fours.

---

## 5. Pitfalls & Lessons Learned

* The grade's cost line is unreliable while five songs record in parallel (+110% reported); measure one after the other.

---

## 6. Open Items & Next Steps

* [ ] Owner decision on the proposal of `2026-12-09_slow_beats` (and on the earlier `2026-12-08_beat_strength_decay`).
* [ ] Come Together stays at 83: the judge says "half" only 80% of the song.
* [ ] M21 (bass chroma) would spare Piece of My Heart.
