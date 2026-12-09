# [2026-12-09] Every other beat on doubled slow songs, promoted

> **Date:** 2026-12-09  
> **Session ID:** lab agent (same session as the M20 cycle)  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Move the halved beats of run `2026-12-09_slow_beats` into production, on the owner's word.  
> **Status:** COMPLETED  
> **Commits:** none (not asked)  
> **Skills Used:** `vialactee-research-manager` (section 5, promoting an approved music result)  
> **Skill Friction:** `vialactee-research-manager`: step 5's synthetic suite of AXIOM-08 cannot run (see section 4)

---

## 1. Context & Motivation

* The M20 cycle ([log](2026-12-09_music_lab_cycle_slow_beats.md)): `beat` 90.3 -> 93.6 open, 90.7 -> 94.9 check, gate
  passed, `bar_position` up; Piece of My Heart 90 -> 78.
* The owner (2026-12-09): "Yes, promote it", to the question that named the cost on Piece of My Heart. Recorded with
  `cycle decide ... --decision approved`.

---

## 2. Changes Made

### Analyzer
* **[MODIFY]** [`music/BeatPlanner.py`](../music/BeatPlanner.py): `play()` reads the tempo judge's `half`
  (`a._octave`, absent on models without it) and hands it to `_plan()`, which keeps per tick the high-band rise (bands
  20-31) and the running share of "half" over 15 s. `_commit()` passes each beat of the chain through the new
  `_played_half()`: while the share is over 0.5 and the beats run at 140 BPM or more, only the half (by order) with the
  larger running mean of log high-band rise (16 beats) is queued. New constants `HALF_TAU_S`, `HALF_SHARE`,
  `HALF_MIN_BPM`, `HIGH_LO`, `HIGH_NEAR`, `PARITY_TAU`; arrays created in `__init__`. Nothing else changed.

### Tests
* **[MODIFY]** [`tests/test_beat_planner.py`](../tests/test_beat_planner.py): judged doubled, the hits with hats are
  played and the others are not; not judged doubled, all are played; the halving path allocates nothing (AXIOM-02).
* **[MODIFY]** `research/tests/test_candidate_half_beat.py`: tests the production planner.

### Lab records
* **[NEW]** `runs/2026-12-09_slow_beats/candidate_as_graded.py`; the model file is now an empty subclass.
* **[MODIFY]** the run's `run.json` (approved), `BACKLOG.md` (M20 done), `STATUS.md`, `INBOX.md`, `SCOREBOARD.md`,
  `scores.json` rebuilt by their tools.

### Documentation
* `docs/architecture/rhythm_engine.md` (§2.D2), `docs/architecture/audio_pipeline.md`, `docs/architecture/system_overview.md`
  (the beats now follow the judge), `docs/contracts/music_analyzer_contract.md` (`signals.beat` row), the DSP skill.
  The list of signals does not change (`beat` stays bridged).

---

## 3. Verification & Testing

* `research.scoreboard.scoreboard`: `beat` 91 -> 94, `bar_position` 68 -> 70 (main analyzer); on all 20 songs `beat`
  equals the candidate's score in the run (largest gap 0.05 point). The scoreboard's stand-in "kick <- beat tag" falls
  73 -> 69, because fewer beats are tagged; it is not a production signal.
* `.venv/Scripts/python.exe -m pytest -q`: 971 passed, 2 failed (`test_axiom_01_frame_execution_time` of
  `test_all_modes_musical_context.py`, Stalagmites in `test_ensemble_modes.py`), both mode timing tests run while the
  scoreboard rebuild loaded the machine; rerun alone: 28 passed.
* `research.guard check music` names the promotion's files only.

---

## 4. Pitfalls & Lessons Learned

* **The synthetic suite of AXIOM-08 crashes on every track, also on the committed code before this change**
  (checked in a temporary worktree at `d454a87`): `research/benchmarks/engine/evaluator.py`'s `MockAudioIngestion` has
  no `multiband_fft_values`, which the signals promoted since 2026-11-27 read. Not fixed here (the evaluator is the
  regression rule's own tool).

---

## 5. Open Items & Next Steps

* [ ] Raspberry Pi cost not measured (on the PC about +0.02 to +0.08 ms a step, within noise).
* [ ] Give `MockAudioIngestion` the 32 bands so the synthetic suite runs again (owner's call: AXIOM-08 tool).
* [ ] Come Together at 83 (judge says half 80% of the song); Piece of My Heart halved (M21 would spare it).
