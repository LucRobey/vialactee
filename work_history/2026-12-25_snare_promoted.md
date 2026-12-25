# 2026-12-25 The snare, promoted

> **Agent / Model:** Claude  
> **Primary Goal:** Move `snare` of run `2026-12-25_snare_net` into production, on the owner's "yes", on the branch `january`.  
> **Status:** COMPLETED  
> **Commits:** one, on `january`, with the lab run and the new snare lists of the truth  
> **Skills Used:** `vialactee-research-manager` (section 5)

## Changes Made

* **[NEW]** [`music/SnareSignal.py`](../music/SnareSignal.py), its weights `music/SnareNet.npz` and [its tests](../tests/test_snare_signal.py). Missing or unfit weights leave the slot empty; a broken block of audio is skipped.
* **[MODIFY]** `MultiBandOnsetAudioAnalyzer.py`, `MusicSignals.py`, `config/music_signals.json`, the contract, three architecture pages, the DSP skill, two tests that list the slots. 26 of the 36 slots are filled.
* **[MODIFY]** the source of truth: a snare is checked when ADTOF and DrumSep both hear it (`research/analyzer_trials/run_drumsep.py`, `second_snare_opinion`). Only the snare lists of the 20 songs changed.
* **[MODIFY]** the lab model file is now an empty subclass (`candidate_as_graded.py` in the run folder keeps the graded version).

## Verification & Testing

* Scoreboard on 20 songs, both models, on `january` before and after: `snare` is the graded candidate's at every one of 339,022 moments. No other signal of any song moved.
* Cost on the PC: about 28 microseconds a tick.

## Open Items

* [ ] With live sound (no look-ahead) each hit is written 83 ms after it is heard.
* [ ] No mode reads it yet, nobody has seen it on lights. Stalagmites is the natural first one.
* [ ] The strength is close to 1 most of the time. Plastic People wrong from 280 to 300 s.
