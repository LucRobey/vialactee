# [2026-11-29] Music lab cycle: brightness (M02)

> **Date:** 2026-11-29  
> **Session ID:** `lab agent`  
> **Agent / Model:** Claude Sonnet 5.5  
> **Primary Goal:** One cycle of the music lab on work list line M02, `brightness`.  
> **Status:** COMPLETED  
> **Commits:** `2ccaab8` (committed by the supervisor; pushed: yes)  
> **Skills Used:** `vialactee-researcher` (through `music-cycle`)  
> **Skill Friction:** `vialactee-researcher`: "the grading seems to punish a correct answer" is listed as a reason to stop only when it makes the result meaningless; a small, measured case (4.5 points) was reported and the cycle finished.

---

## 1. Context & Motivation

* Launched with `/music-cycle` and no argument: first `open` line of `research/scoreboard/BACKLOG.md`, M02.
* `brightness` was copied from `context.vertical_center` and scored 20 on 20 tracks.

---

## 2. Changes Made

### Candidate
* **[NEW]** [`research/experiments/models/BandBrightnessAudioAnalyzer.py`](../research/experiments/models/BandBrightnessAudioAnalyzer.py):
  power-weighted centre of the spectrum in octaves, from the 32 bands up to 16 kHz, on a fixed scale (0 at 100 Hz,
  1 at 3.2 kHz), delayed to speaker time, empty in silence. Claims the `brightness` slot.
* **[NEW]** [`research/tests/test_candidate_brightness_bands.py`](../research/tests/test_candidate_brightness_bands.py): 6 tests.

### Run folder
* **[NEW]** [`research/scoreboard/runs/2026-11-29_brightness_bands/`](../research/scoreboard/runs/2026-11-29_brightness_bands/PROPOSAL.md):
  plan, proposal, open and check results, `tune_brightness.py`, `timing_and_scale.py`, `open_facts.py`.

### Records
* **[MODIFY]** `research/scoreboard/BACKLOG.md` (M02 proposed), `research/OWNER_QUESTIONS.md` (one question on the
  grading), `research/scoreboard/STATUS.md` and `research/INBOX.md` (rebuilt by the tools).

---

## 3. Verification & Testing

* **Command**: `cycle grade` / `cycle check` on `BandBrightnessAudioAnalyzer`
  * **Result**: open tracks 90.6 (production 23.3), check tracks 91.2 (production 17.3); gate passed on both. One grade.
* **Command**: `.venv/Scripts/python.exe -m pytest -q research/tests tests/governance`
  * **Result**: first run 241 passed, 150 subtests passed, no failure. A last run, minutes later: 19 failures, all of
    `test_a_mode_that_reads_the_record_says_the_signals_are_not_rated` on the files in `modes/` being edited by
    someone else at that moment. `research/tests` alone: 173 passed, 20 subtests passed.
* **Command**: `.venv/Scripts/python.exe -m research.guard check music`
  * **Result**: not OK. It names 19 files in `modes/`, `tests/test_heard.py` and `utils/heard.py`, none touched by this
    run: someone else was working in the repository (files written at the same time, commits made at 01:11 to 01:13).
* **Hardware**: nothing run on the installation or on the Raspberry Pi.

---

## 4. Architecture Decisions & Trade-offs

* No fitted number. Fitting the position of the lowest bands gained under 1 point and was left out.
* The value is written at its exact speaker time, although one tick of delay scores 95.1 instead of 90.6 on the open
  tracks (see the pitfall below).
* Empty slot in silence rather than a held or invented value.

---

## 5. Pitfalls & Lessons Learned

* `grade.follow_score` averages three 60 Hz ticks that start at the truth instant, so their middle is 17 ms late. The
  truth's own measure placed exactly scores 95.1, and 99.2 read one tick later (`open_facts.py`). A delay that looks
  like an improvement on a fast level curve may be only this.
* A delay line that waits `now - t >= lookahead` can slip by one tick on rounding; the candidate takes the entry
  closest to the look-ahead (half a tick of tolerance), and its grade matched the offline replay.

---

## 6. Open Items & Next Steps

* [ ] Owner: yes or no on the proposal (`research/INBOX.md`).
* [ ] Owner: the grading question on the 17 ms.
* [ ] If approved: move the rule into `music/` and take `brightness` out of the bridged slots.
