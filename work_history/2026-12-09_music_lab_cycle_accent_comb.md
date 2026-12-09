# 2026-12-09 Music lab cycle: a tempo comb shaped like the music (M26)

> **Date:** 2026-12-09  
> **Session ID:** lab agent  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Measure the accent profile of the music (beat, "and", sixteenths, bar) and use it as the tempo comb.  
> **Status:** COMPLETED (dropped)  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The owner (2026-12-09): shape the comb like the music, measured rather than guessed (after M23's guessed weights); try a beat-long and a bar-long comb; never miss a beat.

---

## 2. Changes Made

### Music lab
* **[NEW]** [`research/experiments/models/AccentCombAudioAnalyzer.py`](../research/experiments/models/AccentCombAudioAnalyzer.py): a memoryless tempo search every 0.5 s with the measured beat profile, overruling production only on persistent non-octave disagreement.
* **[NEW]** run folder [`research/scoreboard/runs/2026-12-09_accent_comb/`](../research/scoreboard/runs/2026-12-09_accent_comb/): PLAN, OPEN, CHECK, FINDINGS, TRACKS + `TRACKS_bpm.png`, `record.py`, `profile.py` + `profile.json`, `replay.py` + replay outputs, `summarize.py`.
* **[MODIFY]** `research/scoreboard/BACKLOG.md`: M26 done (dropped), M25 updated. STATUS.md and INBOX.md rebuilt.

---

## 3. Verification & Testing

* Offline replay on the open songs (recording of production's onset curve): beat and bar combs, sharpened variants, with and without halving, and the correction-only use.
* `cycle grade` x1 (matches the replay): bpm 77.2 -> 82.8 open, beats found 91.9 -> 92.2, gate passed.
* `cycle check`: bpm 88.6 against production 89.8, gate passed. Dropped.
* `pytest -q research/tests tests/governance`: 304 passed. `research.guard check music`: OK.

---

## 4. Architecture Decisions & Trade-offs

* Replaying offline first saved grades: one grade matched the replay within half a point.

---

## 5. Pitfalls & Lessons Learned

* The drum accents do not separate doubled slow songs from truly fast ones (the "and" is 0.48 in Come Together, 0.27 in the fast songs, 0.59 and 0.80 in songs never doubled).
* The open-side gain of a correction came from one song (Plastic People); a check set without such a song can only show its cost.

---

## 6. Owner's conclusion (2026-12-09, after the report)

* The owner prefers this technique (a comb shaped like the measured music) to production's, even though it did not pass the tempo check: "For the beat it doesn't change much, I feel, but I prefer this technique. But it's very good for the rest."
* Agreed conclusions:
  - Production's comb is wrong in principle (it counts every hit between beats against the tempo); the measured profile is the reusable result: beat 1, "and" 0.47, sixteenths 0.10-0.15, elsewhere about 0.07.
  - The beats did not move because the planner already places them on the hits at their real weight; the comb only gives it the period.
  - Two runs (M23, M26) show that a tempo and its double cannot be told apart from the drum accents; stop trying combs for that, use another clue (the bass, M21).
  - With only 10 songs per side, a gain carried by one song (Plastic People) cannot pass a check set that has none like it.
* New direction, written in the work list: M27 (a confidence for each beat from the profile), M28 (`bar_position` from bar profiles measured per instrument), M24 updated (the per-song profile as a live groove signal: sparse / eighths / sixteenths / syncopated / swing, and section changes), M25 (the stuck-tempo correction with a guard against songs that change tempo). Documented in `docs/architecture/rhythm_engine.md` §C.

---

## 7. Open Items & Next Steps

* [ ] M25: the non-octave correction with a guard against songs that change tempo, chosen on open songs.
* [ ] M21: the bass as the clue between a tempo and its double.
