# 2026-12-23 The level of the other instruments, promoted

> **Date:** 2026-12-23  
> **Session ID:** lab agent (same session as the M37, M38 and M39 cycles)  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Move `other_level` of run `2026-12-22_voice_timbre` into production, on the owner's word.  
> **Status:** COMPLETED  
> **Commits:** one, on main, with the records of the three lab runs (the owner asked for the push)  
> **Skills Used:** `vialactee-research-manager` (section 5)  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The voice cycle ([log](2026-12-22_music_lab_cycle_voice_timbre.md)). The owner, 2026-12-23: "yes" to the corrected `other_level` in the main analyser and the push to `main`. `vocal_level` stays in the lab.

## 2. Changes Made

* **[NEW]** [`music/OtherLevelSignal.py`](../music/OtherLevelSignal.py) and [its tests](../tests/test_other_level_signal.py). No change to the front end.
* **[MODIFY]** `MultiBandOnsetAudioAnalyzer.py`, `MusicSignals.py`, `config/music_signals.json`, the contract, `audio_pipeline.md`, `rhythm_engine.md`, `system_overview.md`, the DSP skill, two tests that list the filled slots.
* **[MODIFY]** the lab model `VoiceTimbreAudioAnalyzer` now fills `vocal_level` only (`candidate_as_graded.py` in the run folder keeps the code).
* **[MODIFY]** `vocal_present` is graded only where two separation tools give the same answer (`measures.presence_agreement`, `scoreboard.AGREED_PRESENCE`), from the M39 cycle ([log](2026-12-23_music_lab_cycle_vocal_present.md)).

## 3. Verification & Testing

* Scoreboard on 20 songs: the recorded `other_level` is identical to the graded candidate's, tick by tick. No other signal of any song moved, for both models.
* A first version failed six tests of `tests/test_tempo_octave_judge.py`, which build the analyzer without a front end; the slot now stays empty there, and a test covers it.
* Cost on the PC: 15.9 microseconds a tick (median).
* Tests: all pass but two, both in `tests/governance/test_docs_parity.py`, known before this work.

## 4. Open Items

* [ ] Weak on Sucker for Pain (36.0), Stayin' Alive (44.4) and Sugar (51.6).
* [ ] Without the look-ahead the owner wants to drop, it would be about 0.12 s late.
* [ ] Raspberry Pi cost not measured. Not tested with a microphone.
