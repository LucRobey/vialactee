# [2026-11-29] The scoreboard compares level signals at the right instant

> **Date:** 2026-11-29  
> **Session ID:** `00ef785a-2653-455c-88fb-d65b8e394880`  
> **Agent / Model:** Claude Sonnet 5.5  
> **Primary Goal:** Fix the 17 ms offset in the grading of level signals, with the owner's approval ("Yes, fix it").  
> **Status:** COMPLETED  
> **Commits:** `bbdc689` (pushed: yes), at the owner's request; rebuilt scores and index row in `91c7b06`  
> **Skills Used:** none (`vialactee-research-manager` section 5 was followed earlier in the session; the grading tools are the owner's to change)  
> **Skill Friction:** none

---

## 1. Context & Motivation

* Run `2026-11-29_brightness_bands` found that `grade.follow_score` compared each truth value (20 a second) with the frames at 0, 17 and 33 ms after it. The question was in `research/OWNER_QUESTIONS.md`.
* Also done before, on a status question: `STATUS.md` had been built before the scoreboard of the `brightness` promotion and still showed 20; it was rebuilt and the M02 row of the work list updated.

---

## 2. Changes Made

* **[MODIFY]** [`research/scoreboard/grade.py`](../research/scoreboard/grade.py): new `centred_ticks` (the frame before, at and after each truth instant), used by `follow_score`.
* **[MODIFY]** [`research/scoreboard/scoreboard.py`](../research/scoreboard/scoreboard.py): the `layers` curve uses it too.
* **[MODIFY]** [`research/tests/test_scoreboard_grading.py`](../research/tests/test_scoreboard_grading.py): two tests (which frames are used; a signal on time beats one a frame early or late).
* Rebuilt `scores.json`, `SCOREBOARD.md`, `STATUS.md`, `INBOX.md`. Updated the grading rules in [`README.md`](../research/scoreboard/README.md), the M02 and M03 rows of [`BACKLOG.md`](../research/scoreboard/BACKLOG.md), and in [`OWNER_QUESTIONS.md`](../research/OWNER_QUESTIONS.md) removed the answered question and added one on the band levels.

---

## 3. Verification & Testing

* **Command**: `python -m research.scoreboard.scoreboard --reuse` with the old code first
  * **Result**: identical to the committed `scores.json`, so the saved recordings are the right ones and every change below comes from the grader.
* **Command**: the same with the new code, compared per signal (20 tracks, both models, same figures)

| Signal | Before | After | Per track |
|---|---|---|---|
| `brightness` | 90.9 | 95.4 | +2.1 to +7.2 |
| `loudness` | 66.4 | 67.2 | -8.0 to +7.5 |
| `band_bass` | 82.8 | 80.0 | -7.6 to -0.5 |
| `band_mid` | 88.6 | 85.8 | -6.1 to -0.5 |
| `band_high` | 93.4 | 90.1 | -8.3 to -0.4 |

  * Every other signal is unchanged. Some candidate stand-ins (bands, `kick_level`) moved too.
* The truth's own brightness measure at its exact time (`open_facts.py` of the brightness run, open tracks): 99.2 now (95.1 before); delayed by one frame it now scores 94.6.
* **Why the bands lost points**: they are late. Open tracks, read as recorded / one frame earlier: bass 78.5 / 81.8, mid 86.4 / 89.0, high 89.4 / 92.6 (`brightness` is best as recorded). A simulation of the offline clock shows that the rule of `BandKickSignals._write_slots` (first entry at least 5 s old) always writes the entry 301 frames old; the rule of `BrightnessSignal` writes the one 300 frames old.
* **Command**: `python -m pytest -q`
  * **Result**: 859 passed, 5 deselected, 513 subtests passed.

---

## 4. Architecture Decisions & Trade-offs

* `music/` was not touched: the band delay is a question for the owner.
* Records of earlier runs keep their old numbers; the README says they are not comparable.
* Unchanged: a level is scored at its best lag within 1 s in steps of 50 ms, so a delay of 50 ms or more is barely punished.

---

## 5. Pitfalls & Lessons Learned

* A grading offset can hide a real delay of the same size: the band levels looked 3 points better than they were.

---

## 6. Open Items & Next Steps

* [x] Committed on 2026-11-30 (see Commits).
* [ ] Owner's answer on the band levels; the effect on the `kick` scores is not measured.
* [ ] Next cycle: M03 `loudness`.
