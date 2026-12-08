# 2026-12-08 Music lab cycle: `no_beat` second pass (M11)

> **Date:** 2026-12-08  
> **Session ID:** `lab agent`  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** One music lab cycle on work list line M11: make `no_beat` find drumless passages where the tempo judge stays sure.  
> **Status:** COMPLETED (proposal waiting for the owner)  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** none

---

## 1. Context & Motivation

* `/music-cycle` with no line named: M11 was the first `open` line of `research/scoreboard/BACKLOG.md`.
* Production's `no_beat` (run `2026-11-27_no_beat`) misses Sucker for Pain's drumless intro (score 52) and Plastic People's breaks (80), because the tempo judge stays sure there.

---

## 2. Changes Made

### Music lab
* **[NEW]** [`research/experiments/models/AttackNoBeatAudioAnalyzer.py`](../research/experiments/models/AttackNoBeatAudioAnalyzer.py): candidate. raw "no beat" = kick gap > 2 s AND (judge < 0.45 OR attack share < 0.08); the attack share is the rise of the 3 lowest bands over their level, over ±1 s.
* **[NEW]** [`research/scoreboard/runs/2026-12-08_no_beat_pulse/`](../research/scoreboard/runs/2026-12-08_no_beat_pulse/): `PLAN.md`, `OPEN.md`, `CHECK.md`, `FINDINGS.md`, `PROPOSAL.md`, `TRACKS.md`, `TRACKS_no_beat.png`, `tune_no_beat_pulse.py` (capture and offline sweeps), `side_checks.py` (wrong "no beat" on ungraded songs, volume test).
* **[NEW]** [`research/tests/test_candidate_attack_no_beat.py`](../research/tests/test_candidate_attack_no_beat.py): 8 tests.
* **[MODIFY]** [`research/scoreboard/BACKLOG.md`](../research/scoreboard/BACKLOG.md): M11 set to `proposed`.

---

## 3. Verification & Testing

* `cycle grade`: `no_beat` 86.1 -> 93.3 on the open tracks, gate passed (grade 2; grade 1 had a bug, see 5).
* `cycle check`: 88.2 -> 88.3 on the check tracks, gate passed.
* `side_checks.py volume`: identical answers at half and double input level on three songs.
* `.venv/Scripts/python.exe -m pytest -q research/tests tests/governance`: 292 passed.
* `research.guard check music`: OK.

---

## 4. Architecture Decisions & Trade-offs

* Kept production's own constants (2 s, 0.45, 5 s majority) and added one constant (0.08); a judge threshold of 0.40 gave +0.7 offline and was not taken.
* A song-relative threshold gave +0.4 offline and was dropped (its gain came from the starting value).

---

## 5. Pitfalls & Lessons Learned

* First grade moved only one song: the candidate measured the rise with the analyzer's weighted kick stream while the replay had chosen the plain sum of the three lowest bands' rises (about 1.6 times lower). Check that a candidate computes exactly the feature the replay picked.
* The open-song gain sat on two songs; the check songs hold few such passages. The same pattern as the `kick_present` runs.

---

## 6. Open Items & Next Steps

* [ ] Owner's decision on `PROPOSAL.md` (check gain is +0.1).
* [ ] Untested: "a lot of attack cancels no beat" for the passages where the kick finder misses kicks (Roadgame 113 s to 131 s, Genesis 152 s to 170 s).
