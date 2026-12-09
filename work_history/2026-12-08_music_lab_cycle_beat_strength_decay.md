# 2026-12-08 Music lab cycle: beat_strength counts held low notes half (M16)

> **Date:** 2026-12-08  
> **Session ID:** `lab agent`  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Run one music lab cycle on work list line M16 (`beat_strength`, second pass).  
> **Status:** COMPLETED  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** none

---

## 1. Context & Motivation

* `/music-cycle` with no line named: M16 was the first `open` line of `research/scoreboard/BACKLOG.md`.
* Run `2026-12-04_beat_strength` found that the low bands also rise on bass and guitar notes (Sweet Child O' Mine's
  drum-less intro read up to 0.86) and suggested the kick finder's decay test ("a kick must die away").

---

## 2. Changes Made

### Music lab
* **[NEW]** [`research/experiments/models/DecayBeatStrengthAudioAnalyzer.py`](../research/experiments/models/DecayBeatStrengthAudioAnalyzer.py):
  production's `beat_strength` with each low rise weighted by how much of the low level is gone 100 ms later (30% or
  more gone counts fully, a held note counts half).
* **[NEW]** [`research/scoreboard/runs/2026-12-08_beat_strength_decay/`](../research/scoreboard/runs/2026-12-08_beat_strength_decay/):
  PLAN, OPEN, CHECK, FINDINGS, PROPOSAL, TRACKS chart, `tune_decay.py`, `fair_map.py` and their outputs.
* **[NEW]** [`research/tests/test_candidate_decay_beat_strength.py`](../research/tests/test_candidate_decay_beat_strength.py).
* **[MODIFY]** [`research/scoreboard/BACKLOG.md`](../research/scoreboard/BACKLOG.md): M16 proposed; new line M22 (the map).

---

## 3. Verification & Testing

* **Grade**: `beat_strength` 77.0 -> 77.6 on the open tracks (replay 77.7), gate passed, every other signal equal.
* **Check**: 78.5 -> 79.2 on the check tracks, gate passed.
* **Command**: `.venv/Scripts/python.exe -m pytest -q research/tests tests/governance`
  * **Result**: 300 passed.
* **Guard**: `research.guard check music` OK.

---

## 4. Architecture Decisions & Trade-offs

* **Soft weight, not a hard gate**: removing held notes completely or the 150 ms hard test loses real long 808 kicks
  (Sucker for Pain -7); counting them half keeps most of the gain.
* **Map left as production's** so the run tests the decay alone; the map is its own idea (M22).

---

## 5. Pitfalls & Lessons Learned

* A gain found offline must be compared at the same map: at -12 dB the decay adds nothing, and a retuned map alone
  gives production's rule +1.4 offline.

---

## 6. Open Items & Next Steps

* [ ] Owner decision on the proposal of `2026-12-08_beat_strength_decay`.
* [ ] M22: retune the `beat_strength` map (grade once, check once).
