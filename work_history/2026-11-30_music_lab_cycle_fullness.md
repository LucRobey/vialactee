# [2026-11-30] Music lab cycle: fullness (work list M04)

> **Date:** 2026-11-30  
> **Session ID:** lab agent  
> **Agent / Model:** Claude Sonnet 5.5  
> **Primary Goal:** One research cycle on `fullness`, alone (`/music-cycle`).  
> **Status:** COMPLETED  
> **Commits:** `6f5570f` (pushed: yes), by the supervisor  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** none

---

## 1. Context & Motivation

* First `open` line of the work list: M04. Nothing produced the `fullness` slot.

---

## 2. Changes Made

* **[NEW]** [`research/experiments/models/BandFullnessAudioAnalyzer.py`](../research/experiments/models/BandFullnessAudioAnalyzer.py): the main analyzer plus `fullness`: 32 bands shared over 8 octaves, 0.5 s average, each octave against a running loud level (histogram with a 60 s half-life, 5 s of future), delay line.
* **[NEW]** [`research/tests/test_candidate_fullness_bands.py`](../research/tests/test_candidate_fullness_bands.py): seven tests on a made-up song.
* **[NEW]** [`research/scoreboard/runs/2026-11-30_fullness_bands/`](../research/scoreboard/runs/2026-11-30_fullness_bands/PROPOSAL.md): plan, offline tuning scripts (`tune_*.py`), `open_facts.py`, open and check results, proposal.
* **[MODIFY]** [`research/scoreboard/BACKLOG.md`](../research/scoreboard/BACKLOG.md): M04 proposed, M12 added. `STATUS.md` and `INBOX.md` rebuilt by the tools.

---

## 3. Verification & Testing

* **Command**: `cycle grade` (once), then `cycle check` (once)
  * **Result**: open tracks 93.1, check tracks 87.7; gate passed on both.
* **Command**: `python -m pytest -q research/tests tests/governance`
  * **Result**: 257 passed, 165 subtests passed.
* **Command**: `python -m research.guard check music`
  * **Result**: OK, every change is inside what the music lab may change.
* Not verified: cost on the Raspberry Pi, a volume change during playback, no light driven by the signal.

---

## 4. Architecture Decisions & Trade-offs

* Each octave's usual level is never taken more than 6 dB under the highest of the eight. It replaced a fixed usual level per octave, which scored higher (95 offline) but depended on the input volume.
* The octave switch is a 12 dB ramp around 18 dB under the usual level (the truth: a step at 15 dB).

---

## 5. Pitfalls & Lessons Learned

* A score on mastered files rewards absolute levels: check any level-based rule at other input volumes before choosing it.
* The two first thresholds of the new tests failed: the lowest mel bands are wider than an octave, so a 110 Hz tone fills 3 octaves.

---

## 6. Open Items & Next Steps

* [ ] Owner's answer on the proposal.
