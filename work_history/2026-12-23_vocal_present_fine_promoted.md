# 2026-12-23 Is someone singing, finer notes promoted

> **Date:** 2026-12-23  
> **Session ID:** lab agent (same session as the three M39 cycles)  
> **Agent / Model:** Claude  
> **Primary Goal:** Move the finer-notes version of `vocal_present` (run `2026-12-23_vocal_present_fine_notes`) into production, on the owner's word.  
> **Status:** COMPLETED  
> **Commits:** one, on main, with the records of the third M39 run (the owner asked for the push)  
> **Skills Used:** `vialactee-research-manager` (section 5)  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The third M39 cycle ([log](2026-12-23_music_lab_cycle_vocal_present_3.md)). The owner, 2026-12-23: "yes" to the main analyser and the push, knowing that a third of the singing is still missed (bar of 30% not met) and that two check songs lose some singing.

## 2. Changes Made

* **[MODIFY]** [`music/AudioIngestion.py`](../music/AudioIngestion.py): `note_bands`, 120 fine bands read from the spectrum it already computes, filled in place.
* **[MODIFY]** [`music/VocalPresentSignal.py`](../music/VocalPresentSignal.py): the answer is the average of the network on the 32 bands and of the one on the fine bands. **[NEW]** its weights `music/VocalPresentNotesNet.npz` (97 KB).
* **[MODIFY]** [its tests](../tests/test_vocal_present_signal.py), the contract, `audio_pipeline.md`, the DSP skill, the work list, the owner's questions (they now say where to correct the voice and drums lanes).
* **[MODIFY]** the lab model file is now an empty subclass (`candidate_as_graded.py` and `net.npz` in the run folder keep the graded version).

## 3. Verification & Testing

* Scoreboard on 20 songs, both models: `vocal_present` is the graded candidate's at every one of 339,022 moments. No other signal of any song moved.
* Cost on the PC, front end and signal together: 0.14 ms a tick before, 0.23 ms after (a tick lasts 16.7 ms).
* Tests: all pass but two, both in `tests/governance/test_docs_parity.py`, known before this work.

## 4. Open Items

* [ ] Where Is My Mind: 64% of the singing missed. The owner corrects its "Voice present" lane, to tell whether the detector or the truth is wrong.
* [ ] It switches more often than a voice does. No mode reads it yet; one that does should not flash at each change.
* [ ] Without the look-ahead the owner wants to drop, it is about half a second late.
* [ ] Raspberry Pi cost not measured. Not tested with a microphone.
