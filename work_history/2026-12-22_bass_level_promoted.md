# 2026-12-22 The level of the bass line, promoted

> **Date:** 2026-12-22  
> **Session ID:** lab agent (same session as the M36 cycle)  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Move `bass_level` of run `2026-12-22_bass_level_low_bands` into production, on the owner's word.  
> **Status:** COMPLETED  
> **Commits:** one, on main, with the truth update and `compare_stems.py` (the owner asked for it)  
> **Skills Used:** `vialactee-research-manager` (section 5)  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The M36 cycle ([log](2026-12-22_music_lab_cycle_bass_level.md)). The owner, 2026-12-22: "yes" to the main analyser with the addition to `music/AudioIngestion.py`, the commit and the push.

## 2. Changes Made

* **[NEW]** [`music/BassLevelSignal.py`](../music/BassLevelSignal.py) and [its tests](../tests/test_bass_level_signal.py).
* **[MODIFY]** `music/AudioIngestion.py` keeps the power of the eleven frequencies from 54 to 162 Hz of the spectrum it already computes (`bass_powers`, filled in place).
* **[MODIFY]** `MultiBandOnsetAudioAnalyzer.py`, `MusicSignals.py`, `config/music_signals.json`, the contract, `audio_pipeline.md`, `rhythm_engine.md`, `system_overview.md`, the DSP skill, two tests that list the filled slots.
* **[MODIFY]** the model file is now an empty subclass (`candidate_as_graded.py` in the run folder keeps the code).

## 3. Verification & Testing

* Scoreboard on 20 songs: the recorded `bass_level` is identical to the graded candidate's, tick by tick. No other signal of any song moved, for both models.
* Cost on the PC: 5.6 microseconds a tick (median), and 1.7 in the front end.
* Tests: 1,020 pass, 2 fail, both in `tests/governance/test_docs_parity.py`, known before this work and mostly from the uncommitted `docs/ideas/core_model_reports/`.

## 4. Open Items

* [ ] Piece of My Heart scores 3.9; the two separation tools barely agree there.
* [ ] Without the look-ahead the owner wants to drop, it would be about 0.07 s late.
* [ ] Raspberry Pi cost not measured. Not tested with a microphone.
