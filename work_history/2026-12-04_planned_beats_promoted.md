# [2026-12-04] Planned beats promoted into the main analyzer

> **Date:** 2026-12-04  
> **Session ID:** lab agent (same session as the M18 cycle)  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Move the beat planner of run `2026-12-04_beat_lookahead` into production, on the owner's word.  
> **Status:** COMPLETED  
> **Commits:** see `git log` (one commit, pushed)  
> **Skills Used:** `vialactee-research-manager` (section 5, promoting an approved music result)  
> **Skill Friction:** the AXIOM-08 synthetic suite crashes on the main analyzer since `bar_position` was promoted (its mock front end has no `multiband_fft_values`), so step 5 of the promotion cannot be run

---

## 1. Context & Motivation

* The M18 cycle ([log](2026-12-04_music_lab_cycle_beat_lookahead.md)) checked a beat planner: `beat` 76.4 -> 90.3 on the open
  tracks, 85.0 -> 90.7 on the check tracks, every song better or equal; archived by the tool because `bar_position` fell
  65.9 -> 62.0 on the check tracks (gate).
* The owner: "first the most important thing is the beat. So if we have a better beat now, we promote it. We promote it,
  we commit, we push. Then we'll take care of bar position."

---

## 2. Changes Made

### Analyzer
* **[NEW]** [`music/BeatPlanner.py`](../music/BeatPlanner.py): the candidate's rule as a helper; `play()` once per tick
  after the flywheel sets `is_beat`, `is_real_beat`, `is_dropped_beat`, `current_beat_tag`, `beat_count`; gives the
  phase and tempo of the planned beats. One change from the graded code: the wait before committing a beat (3 s) is
  capped at the look-ahead minus 1 s, so a look-ahead under 4 s still plays beats on time (no effect at 5 s).
* **[MODIFY]** [`music/MultiBandOnsetAudioAnalyzer.py`](../music/MultiBandOnsetAudioAnalyzer.py): builds, resets and calls
  the planner; the flywheel's own beats are counted in `_fly_count` for its lock test; `beat_phase` from the planner.
  Still 621 lines (AXIOM-07 ratchet).
* **[MODIFY]** [`music/DyadicMetricalAudioAnalyzer.py`](../music/DyadicMetricalAudioAnalyzer.py): `PLANNED_BEATS = False`,
  keeps its flywheel beats and half-beats.
* **[MODIFY]** [`music/BarPositionSignal.py`](../music/BarPositionSignal.py): reads the phase and tempo of the beats played.

### Tests
* **[NEW]** [`tests/test_beat_planner.py`](../tests/test_beat_planner.py): waits for the speakers, one beat on each scripted
  hit, phase in range, reset, disabled planner changes nothing, no allocation per tick (AXIOM-02).
* **[MODIFY]** `tests/test_oracle_analyzer.py`: the three tests that force a flywheel beat by hand switch the planner off;
  the pulse test checks the flywheel's own count.

### Documentation
* **[MODIFY]** `docs/architecture/rhythm_engine.md` (new §2.D2), `audio_pipeline.md`, contract §6 and the `beat` row,
  `docs/reference/configuration_schemas.md`, the DSP skill.

### Lab records
* **[MODIFY]** `research/experiments/models/LookaheadBeatAudioAnalyzer.py` is now an empty subclass; the code as graded is
  `runs/2026-12-04_beat_lookahead/candidate_as_graded.py`.
* **[NEW / MODIFY]** the run's `run.json` (reopened, approved), `PROPOSAL.md`; `BACKLOG.md` (M18 done, M19 `bar_position`
  next, M20); the answered question removed; `STATUS.md`, `INBOX.md`, `SCOREBOARD.md`, `scores.json` rebuilt by their tools.

---

## 3. Verification & Testing

* **Scoreboard** (`research.scoreboard.scoreboard`, 20 tracks): the main analyzer equals the graded candidate on every
  track and every signal (0 differences); `beat` 81 -> 91, `bar_position` 58 -> 60 (open) and 56 -> 59 (all truth).
  `DyadicMetricalAudioAnalyzer` unchanged.
* **Command**: `.venv/Scripts/python.exe -m pytest -q` -> all pass (result in the commit's session).
* **AXIOM-08 synthetic suite**: crashes on every track, before and after this change (mock front end lacks
  `multiband_fft_values`, read by `BarPositionSignal` since its promotion). Not run.

---

## 4. Architecture Decisions & Trade-offs

* The planner runs after the flywheel, inside `detect_band_peaks`, so `bar_position`, the context and the modes all see
  the planned beats. The flywheel still runs: it gives the tempo, and its phase steers nothing else.
* The tempo (`bpm`, `effective_bpm`) is not changed.

---

## 5. Pitfalls & Lessons Learned

* A look-ahead shorter than the commit wait would have played every beat late: found by the unit test with a 2 s
  look-ahead.

---

## 6. Open Items & Next Steps

* [ ] M19: `bar_position` on the planned beats (the owner's next item).
* [ ] M20: the four slow songs heard at double speed; `bpm` from the planner's tempo.
* [ ] Repair the synthetic suite's mock front end (32 bands) so AXIOM-08 can run again.
* [ ] Raspberry Pi cost not measured (+0.14 ms per step on the PC).
