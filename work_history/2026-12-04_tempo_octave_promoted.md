# 2026-12-04 Half of a fast tempo moved into the main analyzer

> **Date:** 2026-12-04  
> **Session ID:** `lab agent` (same session as the music lab cycle of the same day)  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Promote the proposal of run `2026-12-04_octave_backbeat` (work list M08) after the owner's approval.  
> **Status:** COMPLETED  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-research-manager` (section 5)  
> **Skill Friction:** `MultiBandOnsetAudioAnalyzer.py` sits at its AXIOM-07 ceiling (621); the hook-in needed four lines, found by writing the three beat flags on one line in `__init__` and `reset`.

---

## 1. Context & Motivation

* Run `2026-12-04_octave_backbeat` proposed reporting half of a fast tempo (bpm 71.3 -> 77.4 open, 77.9 -> 89.8 check, beats unchanged). Owner: "I like your idea, so let's do it. The most important thing is to have the beats, not to know that it's a BPM of that much." The owner prefers the lowest plausible tempo. Recorded with `cycle decide ... --decision approved`.

---

## 2. Changes Made

### Analyzer
* **[NEW]** [`music/TempoOctaveJudge.py`](../music/TempoOctaveJudge.py): the graded rule. After each sweep with enough sound, half if B >= 140, B/2 >= bpm_min and p(B/2) > 0.55 p(B), reusing the analyzer's templates and score buffers.
* **[MODIFY]** [`music/MultiBandOnsetAudioAnalyzer.py`](../music/MultiBandOnsetAudioAnalyzer.py): creates, resets and calls it right after the tempo sweep; new `effective_bpm` (what the `Listener` reports as `bpm`); `standalone_bpm` and the benchmark telemetry's `bpm` now report it too, as `DyadicMetricalAudioAnalyzer` already did. Its own `bpm`, phase, flywheel and beats are unchanged. 620 lines (limit 621).
* `DyadicMetricalAudioAnalyzer` keeps its own `effective_bpm` (sub-pulse), so what it reports is unchanged.
* `modes/` unchanged. Five modes read `bpm` and now run at half speed on halved songs: `Cast_mode_base`, `Chromatic_chaser_mode`, `Extending_waves_mode`, `Impact_shockwave_mode`, `Negative_space_mode`.

### Contract and documents
* Contract §6 rows `bpm` and `standalone_bpm`; `rhythm_engine.md` (judge section); `audio_pipeline.md` (file table). No slot added, so `MusicSignals`, `config/music_signals.json` and the governance test are unchanged.

### Lab records
* [`OctaveJudgeAudioAnalyzer.py`](../research/experiments/models/OctaveJudgeAudioAnalyzer.py) is now an empty subclass; the graded code is `candidate_as_graded.py` in the run folder.
* `research/tests/test_candidate_octave_judge.py` compares with production's raw tempo (production now reports the half too).
* Work list: M08 done; M14 low priority and M15 done as not needed, both on the owner's words. `OWNER_QUESTIONS.md`: the Sucker for Pain question no longer decides beat halving, only whether `beat` is graded fairly there.

### Tests
* **[NEW]** [`tests/test_tempo_octave_judge.py`](../tests/test_tempo_octave_judge.py) (7 tests, one of them the AXIOM-02 memory test).

---

## 3. Verification & Testing

* **Scoreboard** (`PY -m research.scoreboard.scoreboard`, 20 tracks), compared with the scores before: only `bpm` of the main analyzer and the per-tick timing changed. `bpm` is identical to the graded candidate on every open track; main analyzer `bpm` 84 on all 20 tracks (was 75). `DyadicMetricalAudioAnalyzer`: no score changed.
* **Synthetic suite (AXIOM-08)**: identical to the previous commit on all 8 tracks (F1@50ms 96.2%, CMLt 95.4%); only CPU timing differs.
* **Command**: `.venv/Scripts/python.exe -m pytest -q` -> 919 passed, 5 deselected, 513 subtests.
* **Guard**: `research.guard check music` flags `music/` and `tests/`, as expected for a promotion (not a lab cycle).

---

## 4. Architecture Decisions & Trade-offs

* A helper file, as section 5 asks; it reads the analyzer's own judge buffers right after the sweep, so the decision costs two dot products per sweep.
* While halved, `beat` falls twice per reported beat. On the owner's word that is fine.

---

## 5. Pitfalls & Lessons Learned

* The lab test compared the candidate's raw tempo with production's reported tempo; after promotion those differ by design, so it now compares raw with raw.

---

## 6. Open Items & Next Steps

* [ ] Cost on the Raspberry Pi (+4% of a listener step on the PC).
* [ ] Watch a halved song on the real installation.
* [ ] M14 (low priority): stop halving really fast songs such as Piece of My Heart.
