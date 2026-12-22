# 2026-12-22 `band_sub`: a lab cycle, then promoted

> **Date:** 2026-12-22  
> **Session ID:** lab agent  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Fill the empty slot `band_sub` (work list M32) and move it into production, on the owner's word.  
> **Status:** COMPLETED  
> **Commits:** one, on main, together with the promotion of `drums_level`  
> **Skills Used:** `music-cycle`, `vialactee-researcher`, `vialactee-research-manager` (section 5)  
> **Skill Friction:** none

---

## 1. Context & Motivation

The owner asked which slots are still empty, then "go" for `band_sub` and the two drum slots, then "yes good job!" to the
promotion, including the addition to `music/AudioIngestion.py`. [Findings](../research/scoreboard/runs/2026-12-22_band_sub_level/FINDINGS.md).

## 2. Changes Made

* **[NEW]** [`music/SubLevelSignal.py`](../music/SubLevelSignal.py) and [its tests](../tests/test_sub_level_signal.py).
* **[MODIFY]** [`music/AudioIngestion.py`](../music/AudioIngestion.py): keeps `sub_mean_square`, the energy from 20 to 60 Hz of the spectrum it already computes. Nothing else changes.
* **[MODIFY]** `MultiBandOnsetAudioAnalyzer.py` (calls it), `MusicSignals.py`, `config/music_signals.json`, the contract, `audio_pipeline.md`, `rhythm_engine.md`, `system_overview.md`, the DSP skill, two tests that list the filled slots.
* **[MODIFY]** the model file is now an empty subclass (`candidate_as_graded.py` in the run folder keeps the code).

## 3. Verification & Testing

* Grade 97.9, check 96.5, gate passed. Scoreboard on 20 songs: `band_sub` 97.2, equal to the graded candidate on the open songs; no other signal of any song moved, for both models.
* Tests: see the last section of [the drum log](2026-12-22_music_lab_cycle_drums_level.md).

## 4. Open Items

* [ ] Raspberry Pi cost not measured. Not tested with a microphone.
