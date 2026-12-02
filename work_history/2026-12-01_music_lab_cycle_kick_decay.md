# 2026-12-01 Music lab cycle: a kick must die away (M10), proposed

> **Date:** 2026-12-01  
> **Session ID:** `lab agent`  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Third cycle of the session: remove the invented kicks of the kick finder (work list M10), the root cause of the two dropped `kick_present` runs.  
> **Status:** COMPLETED (proposal waiting for the owner)  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** `vialactee-researcher`: `CHECK.md` gives the check number of the target only, so a candidate that changes other signals on purpose (here `kick_present`, `no_beat`) can only say "not worse by more than 1 point" for them on the check tracks.

---

## 1. Context & Motivation

* The owner said "continue" after two dropped `kick_present` runs whose findings pointed at the kick finder's false kicks.
* M10 note: weakest on electronic songs; "look at what is missed and what is invented before changing anything".

---

## 2. Changes Made

### Music lab
* **[NEW]** [`research/experiments/models/KickDecayAudioAnalyzer.py`](../research/experiments/models/KickDecayAudioAnalyzer.py): `DecayBandKickSignals` (subclass of `music/BandKickSignals.py`) holds each kick candidate 150 ms and keeps it only if the three lowest bands fell to at most 70% of their level at the hit.
* **[NEW]** [`research/scoreboard/runs/2026-12-01_kick_false_alarms/`](../research/scoreboard/runs/2026-12-01_kick_false_alarms/PROPOSAL.md): `PLAN.md`, `OPEN.md`, `CHECK.md`, `FINDINGS.md`, `PROPOSAL.md`, `run.json`, `tune_kick_fa.py` (capture, exact replay, `look`, `where`, `separate`, `sweep`, `sweep_decay`).
* **[NEW]** [`research/tests/test_candidate_kick_decay.py`](../research/tests/test_candidate_kick_decay.py): made-up song (thumps, held bass notes, notes replacing each other, silence): slots None before the speakers, values in range, thumps kept, held notes refused, never more kicks than production.
* **[MODIFY]** [`research/scoreboard/BACKLOG.md`](../research/scoreboard/BACKLOG.md): M10 proposed.
* `STATUS.md` and `INBOX.md` rebuilt by the tools. Capture under `research/scoreboard/output/tune_kick_fa/` (not committed).

---

## 3. Verification & Testing

* **Replay**: production's finder replayed tick for tick from the capture (75.2, same as `OPEN.md`).
* **Grade**: `kick` 81.5 (production 75.2), replay 81.6; `kick_present` 88.3 (81.0), `no_beat` 86.1 (84.0); gate passed.
* **Check**: `kick` 87.2 against production 84.7; gate passed.
* **Command**: `.venv/Scripts/python.exe -m pytest -q research/tests tests/governance` → 263 passed, 165 subtests passed.
* **Command**: `.venv/Scripts/python.exe -m research.guard check music` → OK.

---

## 4. Architecture Decisions & Trade-offs

* The decision waits 150 ms on the arrival side; the 5 s look-ahead absorbs it. The refractory time counts from the candidate so the live rule equals the replay.
* The long-memory peak floor (+0.5) was left out: one more constant for under a point.

---

## 5. Pitfalls & Lessons Learned

* The first made-up bass line (notes replacing each other without a gap) kept 3 of 7 notes as kicks: the old note leaving the analysis window looks like a decay. Recorded as a known limit; the test now checks both cases.
* Measuring where the invented kicks sit (inside or outside kick passages, place in the beat) pointed to bass notes before any tuning.

---

## 6. Open Items & Next Steps

* [ ] Owner: decision on the proposal (promotion into `music/BandKickSignals.py`).
* [ ] After a decision: re-measure whether a `kick_present` rule now gains on the check tracks.
* [ ] Piece of My Heart misses half its kicks (low-band share test): a separate idea.
