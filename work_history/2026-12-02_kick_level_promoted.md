# 2026-12-02 The new `kick_level` signal moved into the main analyzer

> **Date:** 2026-12-02  
> **Session ID:** `lab agent` (same session as the kick work of 2026-12-01)  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Promote the proposal of run `2026-12-02_kick_level_envelope` (work list M06) after the owner's approval ("Yes, promote it").  
> **Status:** COMPLETED  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-research-manager` (section 5)  
> **Skill Friction:** `vialactee-researcher`: its "Speaker time" rule names `BandKickSignals` as the example, whose "at least look-ahead old" write is one tick late; the closest-tick rule (`BrightnessSignal`, now `KickLevelSignal`) should be the example. Not changed here.

---

## 1. Context & Motivation

* Run `2026-12-02_kick_level_envelope` proposed `kick_level` (67.9 open, 68.1 check; stand-in 59.7 / 63.4). Owner: "Yes, promote it". Recorded with `cycle decide ... --decision approved`.

---

## 2. Changes Made

### Analyzer
* **[NEW]** [`music/KickLevelSignal.py`](../music/KickLevelSignal.py): the graded rule (excess of the three lowest bands above their bed within 0.25 s, plus half a kick envelope falling 200 dB/s above a floor 60 dB under the loudest recent kick; scaled to 0..1; written at the tick closest to speaker time).
* **[MODIFY]** [`music/BandKickSignals.py`](../music/BandKickSignals.py): public `kick_count` and `kick_time(i)`, the hand-over that replaces the candidate's read of private fields.
* **[MODIFY]** [`music/MultiBandOnsetAudioAnalyzer.py`](../music/MultiBandOnsetAudioAnalyzer.py): creates, resets and calls it once per tick after the kick finder (619 lines, limit 621). `DyadicMetricalAudioAnalyzer` inherits it.
* **[MODIFY]** [`music/MusicSignals.py`](../music/MusicSignals.py): `kick_level` added to `PRODUCED`.
* `modes/` unchanged: no mode reads `kick_level`.

### Contract and documents
* `config/music_signals.json` (produced, new meaning), the analyzer contract (§6: 10 produced slots, row), `audio_pipeline.md`, `system_overview.md`, `rhythm_engine.md`, `configuration_schemas.md`, skills `vialactee-dsp-engine` and `vialactee-mode-creator`.

### Lab records
* [`KickLevelAudioAnalyzer.py`](../research/experiments/models/KickLevelAudioAnalyzer.py) is now an empty subclass; the graded code is `candidate_as_graded.py` in the run folder.
* Work list M06 done; `OWNER_QUESTIONS.md` (Raspberry Pi cost, signal rating: 16 signals); status and inbox rebuilt.

### Tests
* **[NEW]** [`tests/test_kick_level_signal.py`](../tests/test_kick_level_signal.py) (6 tests, one of them the AXIOM-02 memory test).
* **[MODIFY]** `tests/governance/test_music_signals_contract.py`, `tests/test_band_kick_signals.py`.

---

## 3. Verification & Testing

* **Scoreboard** (`PY -m research.scoreboard.scoreboard`, 20 tracks), compared with the scores before: `kick_level` identical to the graded candidate on every open track (67.9; check 68.1 as the cycle tool counts, 68.8 on the nine check tracks with checked truth); every other signal and stand-in unchanged, both models (0 values changed).
* **Command**: `.venv/Scripts/python.exe -m pytest -q` → 908 passed, 5 deselected, 513 subtests.
* Not run: the AXIOM-08 synthetic suite (beat and tempo untouched); flash gate (no mode reads the slot).

---

## 4. Architecture Decisions & Trade-offs

* A separate helper file, as section 5 asks; the kick times come through two small public accessors of `BandKickSignals`.
* The slot is `None` for the first look-ahead seconds, like the others.

---

## 5. Pitfalls & Lessons Learned

* The cycle tool's headline averages a track without checked truth with its "all truth" value (Sugar on the check set): 68.1, against 68.8 on checked truth only. Worth knowing when comparing with stand-ins.

---

## 6. Open Items & Next Steps

* [ ] A mode that reads `kick_level` (choreography lab).
* [ ] Cost on the Raspberry Pi.
* [ ] The one-tick delay of the band levels and `kick` in `BandKickSignals` (standing owner question).
