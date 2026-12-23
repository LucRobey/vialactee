# 2026-12-23 Is someone singing, promoted

> **Date:** 2026-12-23  
> **Session ID:** lab agent (same session as the two M39 cycles)  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Move `vocal_present` of run `2026-12-23_vocal_present_more_songs` into production, on the owner's word.  
> **Status:** COMPLETED  
> **Commits:** one, on main, with the records of the second M39 run (the owner asked for the push)  
> **Skills Used:** `vialactee-research-manager` (section 5)  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The second M39 cycle ([log](2026-12-23_music_lab_cycle_vocal_present_2.md)). The owner, 2026-12-23: "yes" to the main analyser and the push, knowing that a third of the singing is missed (the run's bar of 30% is not met).

## 2. Changes Made

* **[NEW]** [`music/VocalPresentSignal.py`](../music/VocalPresentSignal.py), its weights `music/VocalPresentNet.npz` (60 KB) and [its tests](../tests/test_vocal_present_signal.py). No change to the front end. No new dependency: the network is computed with numpy.
* **[MODIFY]** `MultiBandOnsetAudioAnalyzer.py`, `MusicSignals.py`, `config/music_signals.json`, the contract, `audio_pipeline.md`, `rhythm_engine.md`, `system_overview.md`, the DSP skill, two tests that list the filled slots.
* **[MODIFY]** the lab model file is now an empty subclass (`candidate_as_graded.py` and `net_as_graded.npz` in the run folder keep the graded version).

## 3. Verification & Testing

* Scoreboard on 20 songs: `vocal_present` is identical to the graded candidate's at every tick. No other signal of any song moved, for both models.
* Cost on the PC: 6 microseconds on most ticks, 58 on the one tick in three where the network runs, 25 on average.
* Tests: all pass but two, both in `tests/governance/test_docs_parity.py`, known before this work.

## 4. Open Items

* [ ] A third of the singing is missed; Where Is My Mind 72%. Next idea: finer notes than the 32 bands.
* [ ] It switches more often than a voice does. No mode reads it yet; one that does should not flash at each change.
* [ ] Without the look-ahead the owner wants to drop, it is about half a second late.
* [ ] Raspberry Pi cost not measured. Not tested with a microphone.
