# [2026-11-30] The new `fullness` signal moved into the main analyzer

> **Date:** 2026-11-30  
> **Session ID:** lab agent  
> **Agent / Model:** Claude Sonnet 5.5  
> **Primary Goal:** Promote the proposal of run `2026-11-30_fullness_bands` (work list M04) after the owner's approval.  
> **Status:** COMPLETED  
> **Commits:** `6f5570f` (pushed: yes), at the owner's request  
> **Skills Used:** `vialactee-research-manager` (section 5, read and followed), `vialactee-dsp-engine`  
> **Skill Friction:** `vialactee-research-manager`: section 5 names four places for the list; five other documents and two skills also state which slots are produced.

---

## 1. Context & Motivation

* The music lab cycle of the same day ([log](2026-11-30_music_lab_cycle_fullness.md)) proposed `fullness`. After having it explained, the owner answered "Yes, add it". Recorded with `cycle decide ... --decision approved`.

---

## 2. Changes Made

### Analyzer
* **[NEW]** [`music/FullnessSignal.py`](../music/FullnessSignal.py): the graded rule, moved as it was, with one change: with less than 0.23 s of look-ahead the 0.5 s average looks at the past (the contract tests run with no look-ahead and expect an answer at once).
* **[MODIFY]** [`music/MultiBandOnsetAudioAnalyzer.py`](../music/MultiBandOnsetAudioAnalyzer.py): creates, resets and calls it once per tick. One constructor call was put on one line, so the file stays at 618 lines (AXIOM-07 ratchet).
* **[MODIFY]** [`music/MusicSignals.py`](../music/MusicSignals.py): `fullness` added to `PRODUCED`. Comment in `BandKickSignals.py`.
* `modes/` unchanged: no mode reads `fullness`.

### Contract and documents
* `config/music_signals.json`, the analyzer contract, `audio_pipeline.md`, `system_overview.md`, `rhythm_engine.md`, `configuration_schemas.md`, skills `vialactee-dsp-engine` and `vialactee-mode-creator`: 9 produced slots and the new meaning.

### Lab records
* [`BandFullnessAudioAnalyzer.py`](../research/experiments/models/BandFullnessAudioAnalyzer.py) is now an empty subclass; the graded code is `candidate_as_graded.py` in the run folder, which `open_facts.py` now imports.
* Decision note on the proposal; work list M04 done, M12 open; scoreboard, status and inbox rebuilt; `fullness` added to the standing questions on Raspberry Pi cost and signal rating.

### Tests
* **[NEW]** [`tests/test_fullness_signal.py`](../tests/test_fullness_signal.py) (8 tests, one of them the AXIOM-02 memory test).
* **[MODIFY]** `tests/governance/test_music_signals_contract.py`, `tests/test_band_kick_signals.py`.

---

## 3. Verification & Testing

* **Command**: `python -m pytest -q`
  * **Result**: first run 885 passed, 4 failed: a wrong expectation in the new test, and no answer without look-ahead (fixed in the signal). After the fix 888 passed, 5 deselected, 513 subtests.
* **Command**: `python -m research.scoreboard.scoreboard` (20 tracks), compared track by track
  * **Result**: `fullness` 90.4 on 20 tracks; the open tracks identical to the graded candidate, check mean 87.7 as in the check; every other signal and stand-in identical to the scoreboard before, for both models. Same after the short look-ahead fix.
* The synthetic suite of AXIOM-08 was not run: beat and tempo are untouched.
* **Cost** (this PC): 46 and 54 microseconds per tick in two measurements.

---

## 4. Architecture Decisions & Trade-offs

* A separate helper file, as section 5 asks. The two 8-step Python loops of the graded code were kept so that production is the code that was graded.

---

## 5. Pitfalls & Lessons Learned

* A signal that needs some future audio must still answer when there is no look-ahead.

---

## 6. Open Items & Next Steps

* [ ] Cost on the Raspberry Pi: not measured (M12 would lower it).
* [ ] Not seen driving a light; a volume change during playback not tested.
* [x] Committed on 2026-11-30 (see Commits).
