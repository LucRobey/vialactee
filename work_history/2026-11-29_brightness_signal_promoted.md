# [2026-11-29] The new `brightness` signal moved into the main analyzer

> **Date:** 2026-11-29  
> **Session ID:** `00ef785a-2653-455c-88fb-d65b8e394880`  
> **Agent / Model:** Claude Sonnet 5.5  
> **Primary Goal:** Promote the proposal of run `2026-11-29_brightness_bands` (work list M02) after the owner's approval.  
> **Status:** COMPLETED  
> **Commits:** none (not asked yet)  
> **Skills Used:** `vialactee-research-manager` (section 5, read and followed)  
> **Skill Friction:** `vialactee-research-manager`: section 5 names four places for the list; five other documents and two skills also state how many slots are copied or produced, and had to be edited too.

---

## 1. Context & Motivation

* The music lab cycle of the same day ([log](2026-11-29_music_lab_cycle_brightness.md)) proposed a measured `brightness`. After a plain-words explanation, the owner answered "yes". Recorded with `research.scoreboard.cycle decide ... --decision approved`.

---

## 2. Changes Made

### Analyzer
* **[NEW]** [`music/BrightnessSignal.py`](../music/BrightnessSignal.py): the graded rule (power-weighted spectral centre in octaves from the 32 bands, fixed scale 100 Hz to 3.2 kHz, `None` in silence, written at speaker time).
* **[MODIFY]** [`music/MultiBandOnsetAudioAnalyzer.py`](../music/MultiBandOnsetAudioAnalyzer.py): creates, resets and calls it once per tick. An unused logger was removed, so the file keeps its 621 lines (AXIOM-07 ratchet). `DyadicMetricalAudioAnalyzer` inherits the signal.
* **[MODIFY]** [`music/Listener.py`](../music/Listener.py): no longer copies `context.vertical_center` into the slot. `vertical_center` itself is unchanged.
* **[MODIFY]** [`music/MusicSignals.py`](../music/MusicSignals.py): `brightness` moved from `BRIDGED` to `PRODUCED`. Comments in `BandKickSignals.py` and `BaseAudioAnalyzer.py`.

### Contract and documents
* [`config/music_signals.json`](../config/music_signals.json), [`docs/contracts/music_analyzer_contract.md`](../docs/contracts/music_analyzer_contract.md), [`audio_pipeline.md`](../docs/architecture/audio_pipeline.md), [`system_overview.md`](../docs/architecture/system_overview.md), [`rhythm_engine.md`](../docs/architecture/rhythm_engine.md), [`configuration_schemas.md`](../docs/reference/configuration_schemas.md): 7 copied slots, 7 produced slots, the new meaning.
* Skills `vialactee-dsp-engine`, `vialactee-mode-creator`, `vialactee-researcher`, and [`research/choreography/BACKLOG.md`](../research/choreography/BACKLOG.md).

### Lab records
* [`BandBrightnessAudioAnalyzer.py`](../research/experiments/models/BandBrightnessAudioAnalyzer.py) is now an empty subclass; the graded code is `candidate_as_graded.py` in the run folder.
* Decision note on the proposal; work list M02 done (M03 notes `claimed_slots = ("loudness",)`); scoreboard, status and inbox rebuilt; `brightness` added to the standing question on Raspberry Pi cost.

### Tests
* **[NEW]** [`tests/test_brightness_signal.py`](../tests/test_brightness_signal.py) (8 tests, one of them the AXIOM-02 memory test).
* **[MODIFY]** `tests/governance/test_music_signals_contract.py`, `tests/test_band_kick_signals.py`.

---

## 3. Verification & Testing

* **Command**: `python -m pytest -q`
  * **Result**: 849 passed before the edits; 857 passed, 5 deselected, 513 subtests after.
* **Command**: `python -m research.scoreboard.scoreboard` (20 tracks), then compared track by track
  * **Result**: `brightness` identical to the graded candidate on all 20 tracks; every other signal identical to the run's baseline and to the previous scoreboard, for both models. Mean `brightness` 20.3 to 90.9.
* The scoreboard's note for `brightness` says "50 ms late". It is a mean over 20 tracks: 19 read 0 ms and one reads 1000 ms, the edge of the search window, although that track scores 90.
* **Cost** (this PC, one process, 3600 ticks, 4 repeats): whole `Listener` step best 0.329 ms with the signal and 0.338 ms without (no measurable difference); `BrightnessSignal.update` alone 4 µs. The 1.1 ms in `scores.json` comes from the parallel scoreboard run, not from this code.
* The synthetic suite of AXIOM-08 was not run: beat and tempo are untouched.

---

## 4. Architecture Decisions & Trade-offs

* A separate helper file, as section 5 asks, using the bands the front end already has.
* Behaviour changes: the legacy `AudioAnalyzer` now leaves `brightness` empty (it received the copy before); the slot is `None` during the first 5 s and in silence.
* No file in `modes/` reads `signals.brightness`, so the lights look the same.

---

## 5. Pitfalls & Lessons Learned

* Edit scripts that write file by file can stop half way; check every replacement before writing any file (watch CRLF).
* The scoreboard averages `lag_ms`, so one track at the edge of the window reads as a delay. Look at the per-track values before believing it.

---

## 6. Open Items & Next Steps

* [ ] Commit, when the owner asks.
* [ ] Cost on the Raspberry Pi: not measured.
* [ ] Not seen driving a light. It moves with every drum hit, so a mode that wants a slow colour must smooth it.
* [ ] Owner's question on the 17 ms the scoreboard reads fast curves late ([`OWNER_QUESTIONS.md`](../research/OWNER_QUESTIONS.md)).
