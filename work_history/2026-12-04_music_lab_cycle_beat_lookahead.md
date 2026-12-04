# 2026-12-04 Music lab cycle: beats planned on the onsets (M18)

> **Date:** 2026-12-04  
> **Session ID:** lab agent  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Improve `beat` (detection and anticipation), asked by the owner as the most important signal.  
> **Status:** COMPLETED (run archived by the tool; question to the owner)  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** the recorder counts a beat when `beat_count` moves as well as when `is_beat` is set; a candidate that changes the beats must own `beat_count` (not written in the procedure)

---

## 1. Context & Motivation

* `/music-cycle` with the owner's request: find ways to improve beat detection and anticipation. No open line covered `beat`; added M18 to `research/scoreboard/BACKLOG.md` and took it.
* Production `beat`: 76.4 on the open tracks, 85.0 on the check tracks (finds 83%, 72% right, 18 ms early).

---

## 2. Changes Made

### Music lab
* **[NEW]** [`research/experiments/models/LookaheadBeatAudioAnalyzer.py`](../research/experiments/models/LookaheadBeatAudioAnalyzer.py): beats planned by dynamic programming on the summed band rises, production's tempo unless another period is 1.2x more regular over 10 s; beats committed 3 s after they are heard and fired at speaker time; `beat_phase` from the planned beats; `bar_position` fed the planned beats; production keeps its own beat count for its tempo finder.
* **[NEW]** [`research/scoreboard/runs/2026-12-04_beat_lookahead/`](../research/scoreboard/runs/2026-12-04_beat_lookahead/): `PLAN.md`, `tune_beat.py` (capture, replay, sweeps, worked moment), `OPEN.md`, `CHECK.md`, `FINDINGS.md`, `TRACKS.md`, `TRACKS_beat.png`.
* **[NEW]** [`research/tests/test_candidate_lookahead_beat.py`](../research/tests/test_candidate_lookahead_beat.py): no beat before the speakers, beats on made-up kicks, phase in range.
* **[MODIFY]** `research/scoreboard/BACKLOG.md` (M18 done, M19 and M20 added), `research/OWNER_QUESTIONS.md` (promote or not), `research/INBOX.md`.

---

## 3. Verification & Testing

* `cycle grade` x3: 79.3 (bug: both beat sets recorded), 90.3 gate failed on bpm (bug: production's lock test read the new count), 90.3 gate passed.
* `cycle check`: beat 90.7 (production 85.0); gate failed: `bar_position` 65.9 -> 62.0 on the check tracks.
* `run_chart`: all 20 songs better or equal on `beat`.
* `.venv/Scripts/python.exe -m pytest -q research/tests tests/governance` -> 280 passed, 165 subtests passed.
* `research.guard check music` -> OK.

---

## 4. Architecture Decisions & Trade-offs

* The planner reads the onsets at the beat itself; the flywheel's window weighted the audio 5 s after it. Committing with no audio after the beat still gives 89.1 (90.3 with 3 s).
* Production's tempo finder and its internal flywheel are untouched; only what is exposed (`is_beat`, `beat_count`, `beat_phase`) changes.
* Cost +0.14 ms per listener step on the PC (+15%), mostly the regularity check every half second. Not measured on the Pi.

---

## 5. Pitfalls & Lessons Learned

* `research/scoreboard/record.py` marks a beat when `listener.beat_count` grows: overriding `is_beat` alone records both beat sets.
* Production's `_run_tempo_and_phase_sweep` reads `beat_count >= 4` as its lock test: keep production's own count for it.

---

## 6. Open Items & Next Steps

* [x] Owner: promote it (2026-12-04), see [the promotion log](2026-12-04_planned_beats_promoted.md).
* [ ] M19: the planner with `bar_position` kept.
* [ ] M20: the doubled slow songs with a second chain at twice the period; `bpm` from the planner's tempo.
