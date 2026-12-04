# [2026-12-04] Music lab cycle: `beat_strength` (M07)

> **Date:** 2026-12-04  
> **Session ID:** `lab agent`  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** One music lab cycle on the first open line of the work list, M07 (`beat_strength`).  
> **Status:** COMPLETED (archived: not proposable on one-tool truth; the owner then accepted the one model and the run was approved and promoted the same day, see [`2026-12-04_beat_strength_promoted.md`](2026-12-04_beat_strength_promoted.md))  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** `vialactee-researcher`: the work list said M07's truth is "checked where two beat trackers agree", but the grader never gives `beat_strength` a checked score (only the beat times are checked; their strength comes from one drum separation). Opening a truth file and `scoreboard.grade_signal` showed it; the line is corrected now.

---

## 1. Context & Motivation

* `/music-cycle` with no line named: M07 was the first `open` line.
* Read `STATUS.md`, `BACKLOG.md`, `config/music_signals.json`, the grading rules, `scoreboard.grade_signal` and
  `analyzer_trials/add_salience.py` (how the truth's strength is built), and the `kick_level` run as a model.

---

## 2. Changes Made

### Lab
* **[NEW]** [`research/experiments/models/BeatStrengthAudioAnalyzer.py`](../research/experiments/models/BeatStrengthAudioAnalyzer.py):
  the main analyzer plus `beat_strength`. It takes the rise of the four lowest bands in dB and the largest value within
  67 ms either side, then maps it under a live 95th-percentile reference of the heard level (a fading histogram,
  look-ahead included): 20 dB under reads 0, 3 dB under reads 1.
* **[NEW]** [`research/scoreboard/runs/2026-12-04_beat_strength/`](../research/scoreboard/runs/2026-12-04_beat_strength/):
  `PLAN.md`, `tune_beat_strength.py` (offline sweeps on the open tracks, on the band capture of `2026-12-01_kick_false_alarms`),
  `OPEN.md`, `CHECK.md`, `FINDINGS.md`, `candidate_as_graded.py`.
* **[MODIFY]** [`research/scoreboard/BACKLOG.md`](../research/scoreboard/BACKLOG.md): M07 marked waiting for the
  owner, its truth column corrected; new line M16 (remove the bass and guitar rise).
* **[MODIFY]** [`research/OWNER_QUESTIONS.md`](../research/OWNER_QUESTIONS.md): one question added at the end.
* **[MODIFY]** `research/INBOX.md`, `research/scoreboard/STATUS.md`: rebuilt by the tools.

---

## 3. Verification & Testing

* **Command**: `PY -m research.scoreboard.cycle grade 2026-12-04_beat_strength --candidate BeatStrengthAudioAnalyzer`
  * **Result**: 77.0 on the open tracks (offline replay 77.1), gate passed.
* **Command**: `PY -m research.scoreboard.cycle check ...`
  * **Result**: 78.5 on the check tracks, gate passed.
* **Command**: `.venv/Scripts/python.exe -m pytest -q research/tests tests/governance`
  * **Result**: 273 passed, 165 subtests passed.
* **Command**: `.venv/Scripts/python.exe -m research.guard check music`
  * **Result**: OK.

---

## 4. Architecture Decisions & Trade-offs

* **Not held from beat to beat.** Holding the value of production's beats scored 59.7 to 73.6 against 77.1 for the
  value read around now: our beats are about 18 ms early and sometimes at another tempo.
* **Live percentile reference.** A histogram of 200 bins, updated in place, reached 77.1 against 78.9 for the
  whole-song reference that live code cannot have. A falling peak reference only reached 71.6.

---

## 5. Pitfalls & Lessons Learned

* The truth's strength is at 1.0 on 58% to 99% of a song's beats; Another One Bites The Dust is constant (its
  score of 44 is noise). Read the spread of a truth before trusting a mean correlation.
* PowerShell drops the quotes of `python -c` strings with track ids such as `"01"`: write a script file instead.

---

## 6. Open Items & Next Steps

* [ ] The owner's answer on M07 (`OWNER_QUESTIONS.md`): a checked strength truth from two separations, or accept the one model.
* [ ] M16 after that answer: keep only the part of the low rise that dies away (bass and guitar leak).
