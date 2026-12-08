# [2026-12-08] Music lab cycle: bpm, telling a fast song from a doubled slow one (M14)

> **Date:** 2026-12-08  
> **Session ID:** `lab agent`  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** One cycle of the music lab on work list line M14: stop the octave judge from halving the really fast songs (Piece of My Heart, Message In A Bottle).  
> **Status:** BLOCKED (needs a locked file; run archived, question to the owner)  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** none

---

## 1. Context & Motivation

* `/music-cycle` with no line named. M12 (`fullness` cost) is conditional on the owner wanting it and the owner has not asked, so the first open line taken was M14.
* Previous run on the subject: `research/scoreboard/runs/2026-12-04_octave_backbeat` (nothing in the drum streams separates the songs; guess left open: the bass notes).

---

## 2. Changes Made

### Run folder
* **[NEW]** `research/scoreboard/runs/2026-12-08_bpm_harmonic_rhythm/`: `PLAN.md`, `FINDINGS.md`, `tune_rhythm.py` (capture of the open tracks, offline bass chroma, looks, replays), `run.json` (archived by `cycle close`).

### Work list and questions
* **[MODIFY]** `research/scoreboard/BACKLOG.md`: M14 back to open with what was learned; new line M21 (bass chroma, blocked on the owner).
* **[MODIFY]** `research/OWNER_QUESTIONS.md`: may the front end measure the bass notes?
* **[MODIFY]** `research/INBOX.md` (rebuilt by `research.inbox`).

No candidate was written: the only working measure needs a signal the analyzer does not have.

---

## 3. Verification & Testing

* **Command**: `.venv/Scripts/python.exe -m pytest -q research/tests tests/governance`
  * **Result**: 292 passed, 165 subtests passed.
* **Command**: `.venv/Scripts/python.exe -m research.guard check music`
  * **Result**: OK.
* No grade, no check, no chart: the run stopped before a candidate (section 5 of the procedure, locked file).

---

## 4. Architecture Decisions & Trade-offs

* **Stopped instead of computing a second spectrum in a candidate**: a candidate cannot reach the spectrum that `music/AudioIngestion.py` computes and discards; computing a second 4096-point FFT every tick on the Pi for a low-priority signal is not a fair candidate, and the promotion would need the front end anyway.

---

## 5. Pitfalls & Lessons Learned

* The guess was backwards: the doubled slow songs have the busier bass (even on both halves of the fast beat), the fast songs the bass that moves every other fast beat.
* The measure only works averaged over ~30 s; window by window the songs overlap (78.6 at best against 82.8).
* A bug in my first averaged replay (`is not` on an integer id) reset the average every call and gave identical numbers to the unaveraged rule: identical results across variants are a sign the variant is not running.

---

## 6. Open Items & Next Steps

* [ ] Owner: yes or no to a bass chroma in `music/AudioIngestion.py` (M21).
* [ ] If yes: candidate with the veto, one grade, one check (Hotel California and Where Is My Mind are the unseen doubled songs).
