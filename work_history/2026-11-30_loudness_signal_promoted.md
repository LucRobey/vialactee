# [2026-11-30] The new `loudness` signal moved into the main analyzer

> **Date:** 2026-11-30  
> **Session ID:** `ff4153cc-8f20-4e42-bfaa-2d7dbe6d98f2`  
> **Agent / Model:** Claude Sonnet 5.5  
> **Primary Goal:** Promote the proposal of run `2026-11-30_loudness_bands` (work list M03) after the owner's approval.  
> **Status:** COMPLETED  
> **Commits:** `91c7b06` (pushed: yes), at the owner's request  
> **Skills Used:** `vialactee-research-manager` (section 5, read and followed)  
> **Skill Friction:** `vialactee-research-manager`: section 5 names four places for the list; five other documents and three skills also state which slots are copied or produced, and had to be edited too.

---

## 1. Context & Motivation

* The music lab cycle of the same day ([log](2026-11-30_music_lab_cycle_loudness.md)) proposed a measured `loudness`.
* The first proposal wrongly said no mode reads it. Told that `Avalanche_bands_mode`, `Beat_blast_kick_mode` and `Ripple_kick_mode` do, the owner answered: "Promote it and we don't care if it changes how the mode will react. We will keep the mode as they are and what they read is a little bit better." Recorded with `cycle decide ... --decision approved`.

---

## 2. Changes Made

### Analyzer
* **[NEW]** [`music/LoudnessSignal.py`](../music/LoudnessSignal.py): the graded rule (power of the 32 bands in dB, -50 dB = 0 to -5 dB = 1, no automatic gain, written at speaker time).
* **[MODIFY]** [`music/MultiBandOnsetAudioAnalyzer.py`](../music/MultiBandOnsetAudioAnalyzer.py): creates, resets and calls it once per tick. One call of the novelty detector was put on two lines, so the file went from 621 to 618 lines (AXIOM-07 ratchet). `DyadicMetricalAudioAnalyzer` inherits the signal.
* **[MODIFY]** [`music/Listener.py`](../music/Listener.py): no longer copies `asserved_total_power` into the slot. The property itself is unchanged.
* **[MODIFY]** [`music/MusicSignals.py`](../music/MusicSignals.py): `loudness` moved from `BRIDGED` to `PRODUCED`. Comments in `BandKickSignals.py` and `BaseAudioAnalyzer.py`.
* `modes/` and `utils/` unchanged, on the owner's word.

### Contract and documents
* [`config/music_signals.json`](../config/music_signals.json), [`music_analyzer_contract.md`](../docs/contracts/music_analyzer_contract.md), [`audio_pipeline.md`](../docs/architecture/audio_pipeline.md), [`system_overview.md`](../docs/architecture/system_overview.md), [`rhythm_engine.md`](../docs/architecture/rhythm_engine.md), [`configuration_schemas.md`](../docs/reference/configuration_schemas.md): 6 copied slots, 8 produced slots, the new meaning.
* Skills `vialactee-dsp-engine`, `vialactee-mode-creator`, `vialactee-researcher` (its `claimed_slots` example is now `silence`).

### Lab records
* [`BandLoudnessAudioAnalyzer.py`](../research/experiments/models/BandLoudnessAudioAnalyzer.py) is now an empty subclass; the graded code is `candidate_as_graded.py` in the run folder.
* Decision note on the proposal; work list M03 done; scoreboard, status and inbox rebuilt; `loudness` added to the standing question on Raspberry Pi cost.

### Tests
* **[NEW]** [`tests/test_loudness_signal.py`](../tests/test_loudness_signal.py) (7 tests, one of them the AXIOM-02 memory test).
* **[MODIFY]** `tests/governance/test_music_signals_contract.py`, `tests/test_band_kick_signals.py`.

---

## 3. Verification & Testing

* **Command**: `python -m pytest -q`
  * **Result**: first run 872 passed, 1 failed (a level in the new test was under the -50 dB end of the scale; the test was wrong, not the signal); after the fix 873 passed, 5 deselected, 513 subtests.
* **Command**: `python -m research.scoreboard.scoreboard` (20 tracks), compared track by track
  * **Result**: `loudness` identical to the graded candidate on all 20 tracks, mean 67.2 to 95.2; every other signal and stand-in identical to the scoreboard before, for both models. 19 tracks read 0 ms delay, Plastic People 1000 ms early (a repeating song; see the proposal).
* **Flash gate** on the three modes that read `loudness`, with the old and the new value (mode code from `modes/`, everything written to the session scratchpad, so `gates.json` and the clip queue are untouched)
  * **Result**: all three pass all rules both times; the most flashes in one second is the same on every passage (2.5 or 3.0, limit 3). Three passages only. Beat blast pumps more on a kick on two of them (0.18 to 0.28 on Plastic People, 0.21 to 0.17 on Nobody Rules the Streets) and moves less in the Plastic People break (0.59 to 0.41); Avalanche and Ripple barely differ.
* **Cost** (this PC): `LoudnessSignal.update` 2.8 µs per tick.
* The synthetic suite of AXIOM-08 was not run: beat and tempo are untouched.

---

## 4. Architecture Decisions & Trade-offs

* A separate helper file, as section 5 asks.
* Behaviour changes: the legacy `AudioAnalyzer` now leaves `loudness` empty, so the three modes fall back to the context's energy under it; the slot is `None` during the first 5 s.

---

## 5. Pitfalls & Lessons Learned

* A search for `.loudness` misses `getattr(sig, "loudness", None)`. Search for the quoted name before saying nothing reads a signal.

---

## 6. Open Items & Next Steps

* [ ] Cost on the Raspberry Pi: not measured.
* [ ] The three modes not watched with the new value; input level of Spotify or the cable not measured.
* [x] Committed on 2026-11-30 (see Commits).
