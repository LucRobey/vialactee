# [2026-11-30] Music lab cycle: loudness (work list M03)

> **Date:** 2026-11-30  
> **Session ID:** lab agent  
> **Agent / Model:** Claude Sonnet 5.5  
> **Primary Goal:** One research cycle on `loudness`, alone (`/music-cycle`).  
> **Status:** COMPLETED  
> **Commits:** `91c7b06` (pushed: yes), by the supervisor  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** none

---

## 1. Context & Motivation

* First `open` line of the work list: M03. The slot `loudness` was a copy of `asserved_total_power`, a level with its own automatic gain.
* The repository already held uncommitted changes of the scoreboard timing fix ([log](2026-11-29_scoreboard_curve_timing_fixed.md)); this run was graded with them, and they were not touched.

---

## 2. Changes Made

* **[NEW]** [`research/experiments/models/BandLoudnessAudioAnalyzer.py`](../research/experiments/models/BandLoudnessAudioAnalyzer.py): the main analyzer plus its own `loudness`: energy of the 32 bands in dB, fixed scale (-50 to -5 dB), delay line, claimed slot.
* **[NEW]** [`research/tests/test_candidate_loudness.py`](../research/tests/test_candidate_loudness.py): seven tests on a made-up song.
* **[NEW]** [`research/scoreboard/runs/2026-11-30_loudness_bands/`](../research/scoreboard/runs/2026-11-30_loudness_bands/PROPOSAL.md): plan, `level_bias.py`, `tune_loudness.py`, `open_facts.py`, open and check results, proposal, the code as graded.
* **[MODIFY]** [`research/scoreboard/BACKLOG.md`](../research/scoreboard/BACKLOG.md): M03 proposed; one blocked idea added. `STATUS.md` and `INBOX.md` rebuilt by the tools.

---

## 3. Verification & Testing

* **Command**: `cycle grade` (once), then `cycle check` (once)
  * **Result**: open tracks 94.0 (production 64.7), check tracks 96.5 (production 69.8); gate passed on both.
* **Command**: `python -m pytest -q research/tests tests/governance`
  * **Result**: 250 passed, 165 subtests passed (run after the new test file was written).
* **Command**: `python -m research.guard check music`
  * **Result**: OK, every change is inside what the music lab may change.
* Not verified: cost on the Raspberry Pi, live input level, no light driven by the signal.

---

## 4. Architecture Decisions & Trade-offs

* Fixed scale, no automatic gain, like `brightness`; it makes the value depend on the input volume. Asked in the proposal.
* Power per band = value^2 x bins (not fitted). One constant, -3.3 dB, measured on the open tracks; it does not change the score.

---

## 5. Pitfalls & Lessons Learned

* Bands are mean magnitudes: a pure tone reads 7 to 15 dB under its true level, broadband music about 3 dB under.

---

## 6. Open Items & Next Steps

* [ ] Owner's answer on the proposal. The owner answered "Yes, promote it" to a proposal that wrongly said no mode reads
  `loudness`. Found before promoting: `Avalanche_bands_mode`, `Beat_blast_kick_mode` and `Ripple_kick_mode` read it
  with `getattr(sig, "loudness", None)`, which the first search (`.loudness`) missed. Proposal corrected, nothing
  promoted and no decision recorded; asked again.
