# 2026-12-04 `beat_strength` moved into the main analyzer

> **Date:** 2026-12-04  
> **Session ID:** `lab agent` (same session as the music lab cycle of the same day)  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Promote run `2026-12-04_beat_strength` (work list M07) after the owner accepted its one-model truth.  
> **Status:** COMPLETED  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-research-manager` (sections 4 and 5)  
> **Skill Friction:** `cycle decide` only takes a proposed run, and `cycle close` cannot reopen an archived one. The run had been archived for its one-tool truth alone, so `run.json` was turned into a proposal by hand (a `reopened` entry says why; no new grade, no new check), then decided with the tool. `MultiBandOnsetAudioAnalyzer.py` is now at its AXIOM-07 ceiling (621 of 621).

---

## 1. Context & Motivation

* The cycle archived the run: 77.0 on the open tracks, 78.5 on the check tracks, gate passed, but the strength truth comes from one drum separation model.
* Asked to choose, the owner answered "(b) Accept one model". Under the owner's rule of 2026-12-01 ("If the results are better than our current model, let's just use the better one"), the signal was promoted. Recorded with `cycle decide 2026-12-04_beat_strength --decision approved`.

---

## 2. Changes Made

### Analyzer
* **[NEW]** [`music/BeatStrengthSignal.py`](../music/BeatStrengthSignal.py): the graded rule, unchanged. It takes the rise of the four lowest bands in dB and the largest value within 4 ticks either side at speaker time, under the fading 95th percentile of the heard level (look-ahead included): 20 dB under reads 0, 3 dB under reads 1.
* **[MODIFY]** [`music/MultiBandOnsetAudioAnalyzer.py`](../music/MultiBandOnsetAudioAnalyzer.py): creates, resets and calls it after the other signal files, reading `self.dE`. One line added (the import); the three calls share existing lines. 621 lines (limit 621).
* `DyadicMetricalAudioAnalyzer` inherits it and writes the same values (same `dE`).
* `modes/` unchanged: no mode reads `beat_strength`.

### Signal list (its four places) and documents
* `MusicSignals.PRODUCED`, `config/music_signals.json` (status, source; meaning now "around now, not held"), contract §6 (row and "who fills a slot", 11 slots), governance test (owner class, range check).
* `audio_pipeline.md` (file table), `rhythm_engine.md`, `system_overview.md`, `configuration_schemas.md` (ten -> eleven slots).

### Lab records
* `BeatStrengthAudioAnalyzer` is now an empty subclass; the graded code is `runs/2026-12-04_beat_strength/candidate_as_graded.py`. `PROPOSAL.md` written.
* Work list: M07 done; M16 (remove bass and guitar rises) open. `OWNER_QUESTIONS.md`: the one-tool question removed (answered); an accents question kept; `beat_strength` added to the Raspberry Pi cost and rating lists.

### Tests
* **[NEW]** [`tests/test_beat_strength_signal.py`](../tests/test_beat_strength_signal.py) (5 tests, one of them the AXIOM-02 memory test).
* `tests/test_band_kick_signals.py`: `beat_strength` added to the slots written by their own files.

---

### The owner's chart (asked the same day)
* **[NEW]** [`research/scoreboard/run_chart.py`](../research/scoreboard/run_chart.py): after a run's check, one chart per target signal of the 20 songs, before (production when the run started) and now (the candidate), plus `TRACKS.md` with the same numbers; refuses a run not yet checked, so the check songs' detail stays hidden while tuning. First drawn for this run (`TRACKS_beat_strength.png`).
* `.claude/skills/music-cycle/SKILL.md` (step 6) and `.agents/skills/vialactee-researcher/SKILL.md` (step 4 and report item 7): every cycle now ends with that chart. `research/scoreboard/README.md` lists the tool.
* Palette: slots 1 and 2 of the dataviz reference palette; its validator was not run (no Node.js on this PC).

## 3. Verification & Testing

* **Scoreboard** (`PY -m research.scoreboard.scoreboard`, 20 tracks): `beat_strength` identical to the graded candidate on every open track (77.0 open, 78.5 check, 77.7 on all 20); no other signal of either analyzer changed.
* Synthetic suite (AXIOM-08) not run: beat and tempo untouched.
* **Command**: `.venv/Scripts/python.exe -m pytest -q` -> 924 passed, 5 deselected, 513 subtests.
* **Guard**: `research.guard check music` flags `music/`, `docs/`, `config/`, `tests/` and the scoreboard files, as expected for a promotion (not a lab cycle).

---

## 4. Architecture Decisions & Trade-offs

* A helper file, as section 5 asks; it reads the analyzer's own `dE`, so nothing it computes is new except a 200-bin histogram.
* The value is not held from beat to beat (holding cost 4 to 17 points in the lab); the contract's meaning was reworded to say so.

---

## 5. Pitfalls & Lessons Learned

* Re-opening an archived run has no tool; the reason and the owner's words are kept in `run.json` and `PROPOSAL.md`.
* The main analyzer has no line left under AXIOM-07: the next promotion needs a line freed first.

---

## 6. Open Items & Next Steps

* [ ] Cost on the Raspberry Pi.
* [ ] Watch it drive a light (no mode reads it yet).
* [ ] M16: keep only the part of the low rise that dies away (bass and guitar leak).
* [ ] The owner's answer on accents (`OWNER_QUESTIONS.md`).
