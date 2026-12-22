# 2026-12-22 Music lab cycle: the scale of `beat_strength`

> **Date:** 2026-12-22  
> **Session ID:** lab agent  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** One cycle of the music lab on work list line M22.  
> **Status:** COMPLETED (proposal waiting for the owner)  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `music-cycle`, `vialactee-researcher`  
> **Skill Friction:** none

---

## 1. Context & Motivation

The owner asked for a music cycle on "the new variables". That can mean several sets; the owner was asked, and this
cycle took the first open line of the work list, which concerns a recently added one. It follows finding 6 of run
`2026-12-08_beat_strength_decay`.

## 2. Changes Made

* **[NEW]** [`MapBeatStrengthAudioAnalyzer.py`](../research/experiments/models/MapBeatStrengthAudioAnalyzer.py): the candidate.
* **[NEW]** [`test_candidate_map_beat_strength.py`](../research/tests/test_candidate_map_beat_strength.py): its tests.
* **[NEW]** [the run folder](../research/scoreboard/runs/2026-12-22_beat_strength_map/FINDINGS.md): plan, sweep, grade, check, findings, proposal, chart.
* **[MODIFY]** [`BACKLOG.md`](../research/scoreboard/BACKLOG.md) line M22; `STATUS.md` and `INBOX.md` rebuilt by the tools.

## 3. Verification & Testing

* Grade: 77.0 -> 78.5 (open). Check, once: 78.5 -> 80.7. Gate passed on both.
* `research/tests`: 243 passed.
* `tests/governance`: 66 passed, 2 failed in `test_docs_parity.py`. The failures shown come from
  `docs/ideas/core_model_reports/`, uncommitted files of other work, left alone.

## 4. Architecture Decisions & Trade-offs

* The best setting of the sweep was refused: its lead came from one song with a nearly constant truth.

## 5. Pitfalls & Lessons Learned

* Compare settings with and without Another One Bites The Dust before choosing one for `beat_strength`.
* The cost line of a grade compares recordings made under different load when the baseline is reused.
