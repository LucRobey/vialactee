# 2026-12-09 Music lab cycle: beat confidence from the accent profile (M27)

> **Date:** 2026-12-09  
> **Session ID:** lab agent  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Measure whether a per-beat confidence (match of the onsets to the measured accent profile) marks production's false beats.  
> **Status:** COMPLETED (dropped, offline, no candidate)  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-researcher` (through `music-cycle`)  
> **Skill Friction:** the procedure assumes a candidate; an offline-only "does it separate?" run closes as archived without grade, check or chart, which the tools accept.

---

## 1. Context & Motivation

* The owner prefers the measured accent profile of run `2026-12-09_accent_comb` and wants it reused; M27 asked whether it
  gives a useful confidence for each beat. The owner said "Start M27", with the agreed first step: measure on the open
  songs whether low confidence marks the beats the grader counts false, and stop before a candidate if it does not.

## 2. Changes Made

* **[NEW]** `research/scoreboard/runs/2026-12-09_beat_confidence/` : `PLAN.md`, `measure.py` (AUC, replay, false-beat
  breakdown), `auc.txt`, `replay.txt`, `false.txt`, `moment.txt`, `FINDINGS.md`, run closed as archived.
* **[MODIFY]** `research/scoreboard/BACKLOG.md` : M27 done (dropped) with the result.
* No candidate, no production file touched.

## 3. Verification & Testing

* Replay of production's recorded beats with the grader's own matching gives F1 93.6 on the open songs (scoreboard: 94).
* `pytest -q research/tests tests/governance`, `research.guard check music`, `research.inbox`: see the run report.

## 4. Architecture Decisions & Trade-offs

* Measured offline on recordings already made (production beats after M20, the onset curve of the accent-comb run), so
  no new recording was needed.

## 5. Pitfalls & Lessons Learned

* Only 5% of production's beats are false; two thirds of them sit on real "and" hits of doubled slow songs and are often
  stronger than the true beat. A local confidence cannot see a period error.
* Production's own peak test is already as good a judge (AUC 0.75) as the profile (0.73).

## 6. Open Items & Next Steps

* [ ] The misses (found 93%) are the larger loss of `beat`: look where no beat is planned near a truth beat.
* [ ] Come Together's false beats belong to the halving (M20 covers 80% of the song) and M21.
* [ ] The confidence as a flash level for the lights (not a filter) needs a contract slot and the owner's eye.
