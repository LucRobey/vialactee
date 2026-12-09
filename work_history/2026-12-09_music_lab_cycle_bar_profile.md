# 2026-12-09 Music lab cycle: the bar profile (M28)

> **Date:** 2026-12-09  
> **Session ID:** lab agent  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Find beat 1 of the bar better, with measured bar profiles per instrument.  
> **Status:** COMPLETED (approved and promoted the same day: [log](2026-12-09_chord_bar_promoted.md))  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The owner launched `/music-cycle M28`. `bar_position` was the weakest beat signal (70).

## 2. Changes Made

* **[NEW]** `research/experiments/models/ChordBarAudioAnalyzer.py`: production's bar counter plus the change of notes.
* **[NEW]** `research/tests/test_candidate_chord_bar.py`; run folder `research/scoreboard/runs/2026-12-09_bar_profile/`.
* **[MODIFY]** `research/scoreboard/BACKLOG.md`: M28, new line M30.

## 3. Verification & Testing

* `bar_position` 67.6 -> 71.1 open, 72.4 -> 81.7 check; gate passed on both.

## 4. Architecture Decisions & Trade-offs

* The instrument profiles of M28 were dropped offline (53 to 56 against 69): drums look the same on 1 and 3.
* One clue, one weight (0.2); a heavier kick looked good in the quick replay and was dropped in the exact one.

## 5. Pitfalls & Lessons Learned

* The quick replay (`fast.py`) reads Message In A Bottle 16 points too high (the count there depends on every small
  difference): settle the last choice with the exact replay of the real class (`exact.py`).
* A bar profile learned live from the count's own answers can lock on a wrong count.

## 6. Open Items & Next Steps

* [x] Owner's decision on the proposal: approved.
* [ ] M30: Roadgame, Genesis, and a weight that drops when the notes say nothing.
