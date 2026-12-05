# [2026-12-05] Eight-beat bar count promoted into the main analyzer

> **Date:** 2026-12-05  
> **Session ID:** lab agent (same session as the M19 cycle)  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Move the eight-beat count of run `2026-12-04_bar_on_planned_beats` into production, on the owner's word.  
> **Status:** COMPLETED  
> **Commits:** see `git log` (one commit, pushed)  
> **Skills Used:** `vialactee-research-manager` (section 5, promoting an approved music result)  
> **Skill Friction:** the AXIOM-08 synthetic suite still crashes on the main analyzer (mock front end without `multiband_fft_values`); not needed here, the beat and the tempo are untouched

---

## 1. Context & Motivation

* The M19 cycle ([log](2026-12-04_music_lab_cycle_bar_on_planned_beats.md)): `bar_position` 57.7 -> 65.3 on the open
  tracks, 62.0 -> 71.5 on the check tracks, gate passed.
* The owner (2026-12-05): "Yes, promote it". Recorded with `cycle decide ... --decision approved`.

---

## 2. Changes Made

### Analyzer
* **[MODIFY]** [`music/BarPositionSignal.py`](../music/BarPositionSignal.py): an eight-state count beside the four-state
  one (evidence on even states; same move rule through the new `_move`), shown while `effective_bpm` is 0.4 to 0.6 of
  the rate of the beats played (`half`, set in `update_from`). Same results as the graded candidate, which ran both
  counts and recomputed the evidence.

### Tests
* **[MODIFY]** `tests/test_bar_position_signal.py`: doubled beats counted in eights; the memory test runs both counts.
* **[MODIFY]** `research/tests/test_candidate_bar_count8.py`: now tests the production counter.

### Documentation
* **[MODIFY]** `docs/architecture/audio_pipeline.md`, `rhythm_engine.md`, the contract (§6 list and the `bar_position`
  row), the DSP skill.

### Lab records
* **[MODIFY]** `research/experiments/models/BarCount8AudioAnalyzer.py` is now an empty subclass; the code as graded is
  `runs/2026-12-04_bar_on_planned_beats/candidate_as_graded.py`.
* **[MODIFY]** the run's `run.json` (approved), `BACKLOG.md` (M19 done), `STATUS.md`, `INBOX.md`, `SCOREBOARD.md`,
  `scores.json` rebuilt by their tools.

---

## 3. Verification & Testing

* **Scoreboard** (`research.scoreboard.scoreboard`, 20 tracks): the main analyzer equals the graded candidate on every
  track (differences under 0.06, the rounding of the run's table); `bar_position` 60 -> 68 (open truth) and 59 -> 67
  (all truth); no other row of the scoreboard moved.
* **Command**: `.venv/Scripts/python.exe -m pytest -q` -> 948 passed, 513 subtests passed.

---

## 4. Architecture Decisions & Trade-offs

* Both counts run on every beat, so switching between them costs nothing and loses no history.
* `DyadicMetricalAudioAnalyzer`, which keeps its flywheel's beats, gets the same switch: where its judge halves the
  tempo its beats also run at double speed.

---

## 5. Pitfalls & Lessons Learned

* None new.

---

## 6. Open Items & Next Steps

* [ ] M20: the doubled slow songs' beats; `bpm` from the planner's tempo.
* [ ] Message In A Bottle halved by the judge part of the time (M14); Nobody Rules the Streets (47) unexplained.
* [ ] Better downbeat evidence: the counter scores about 70 even on the truth's own beats.
* [ ] Raspberry Pi cost not measured.
