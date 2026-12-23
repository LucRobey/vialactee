# 2026-12-23 Are drums playing, promoted

> **Agent / Model:** Claude  
> **Primary Goal:** Move `drums_present` of run `2026-12-23_drums_present_kick_runs` into production, on the owner's word ("let's go yes").  
> **Status:** COMPLETED  
> **Commits:** one, on main, with the records of the M34 run and its grading rule (the owner asked for the push)  
> **Skills Used:** `vialactee-research-manager` (section 5)

## Changes Made

* **[NEW]** [`music/DrumsPresentSignal.py`](../music/DrumsPresentSignal.py) and [its tests](../tests/test_drums_present_signal.py). `music/DrumsLevelSignal.py` now shows the level it has just heard (`heard`), the only change to existing code besides the wiring.
* **[MODIFY]** `MultiBandOnsetAudioAnalyzer.py`, `MusicSignals.py`, `config/music_signals.json`, the contract, three architecture pages, the DSP skill, two tests that list the filled slots. 25 of the 36 slots are filled.
* **[MODIFY]** the lab model file is now an empty subclass (`candidate_as_graded.py` in the run folder keeps the graded version).

## Verification & Testing

* Scoreboard on 20 songs, both models: `drums_present` is the graded candidate's at every one of 339,022 moments. No other signal of any song moved.
* Cost on the PC: about 2 microseconds a tick.
* Tests: all pass but two, both in `tests/governance/test_docs_parity.py`, known before this work.

## Open Items

* [ ] Without the look-ahead, 18.8% wrongly on and one second late (replay).
* [ ] Hi-hats alone read as no drums. Pumped Up Kicks wrong from 194 to 204 s; Bohemian Rhapsody misses 36% of its drums.
* [ ] Raspberry Pi cost not measured. Not tested with a microphone. No mode reads it yet.
