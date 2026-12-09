# 2026-12-09 Music lab cycle: the missed beats (M29)

> **Date:** 2026-12-09  
> **Session ID:** lab agent  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Find why production misses real beats and fix the largest fixable cause.  
> **Status:** COMPLETED (proposal waiting for the owner)  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** none

---

## 1. Context & Motivation

* After M27 the owner said "Study missed beats", then "try it" to a candidate for Come Together's wrong half.

## 2. Changes Made

* **[NEW]** `research/experiments/models/HatKickHalfAudioAnalyzer.py`: the half of the doubled beats chosen on hats x kick.
* **[NEW]** `research/tests/test_candidate_hat_kick_half.py`; run folder `research/scoreboard/runs/2026-12-09_beat_misses/`.
* **[MODIFY]** `research/scoreboard/BACKLOG.md`: M29.

## 3. Verification & Testing

* `beat` 93.6 -> 94.5 open, 94.9 -> 94.9 check; gate passed on both.

## 4. Architecture Decisions & Trade-offs

* Equal weights and M20's 16 beats kept: nothing fitted. "Never switch" scored as well but by luck (75 from a wrong start).

## 5. Pitfalls & Lessons Learned

* The first diagnosis, read from the intervals between *played* beats, was wrong. Record the planner's internals before
  naming a cause: the count did not slip, the preference flipped.

## 6. Open Items & Next Steps

* [ ] Owner's decision on the proposal.
* [ ] Genesis 107-117 s: beats about 96 ms off.
