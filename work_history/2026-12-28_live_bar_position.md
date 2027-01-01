# [2026-12-28] The number of the beat in the bar, with live sound

> Replaced on 2027-01-01: `music/BarPositionSignal.py` now counts live sound by itself, and `music/LiveBarPosition.py` is gone.

> **Date:** 2026-12-28  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Repair `bar_position`, which was always 1 with live sound.  
> **Status:** IN REVIEW  
> **Commits:** on branch `claude/project-thread-b1fr7y`, for `full-app` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

* Found while building the Music Analyser page. The owner said yes to the repair on 2026-12-28.
* Cause: `BarPositionSignal` judges a beat, when it plays, from the music up to two beats after it. With live sound that music has not happened. No beat was ever judged, all four positions stayed equal, and the first one was shown.
* `january` has the same fault: the file is identical there. No light effect reads this signal today.

---

## 2. Changes Made

* **[NEW]** [`music/LiveBarPosition.py`](../music/LiveBarPosition.py): each beat is judged about two beats later, once it is heard, and corrects the count that goes on meanwhile. 0 (not known) until 8 beats are judged.
* **[MODIFY]** [`music/BarPositionSignal.py`](../music/BarPositionSignal.py): two pieces of `_beat` became functions that both share. Nothing changes with the 5 s look-ahead.
* **[MODIFY]** [`research/scoreboard/live_beat.py`](../research/scoreboard/live_beat.py): also grades the number of the beat for the 20 known songs.
* **[MODIFY]** `app/pages/music.js`: the page no longer hides this value with a live input.
* **[NEW]** [`tests/test_live_bar_position.py`](../tests/test_live_bar_position.py).

---

## 3. Verification & Testing

* `python -m research.scoreboard.live_beat known`: right number on 76.8% of the beats, average of 20 songs (open songs 74, check songs 80). With the 5 s look-ahead: 80.1% (74.8 and 85.3). A random choice gives 25%.
* Under 60%: Piece of My Heart 24, Genesis 38, Bohemian Rhapsody 56, Hotel California 58, Roadgame 58. The same five are the weakest, or nearly, with the look-ahead.
* Nothing was tuned: the weights are those of `BarPositionSignal`.
* After a cut to another song, rough test from recorded values: right on 43% of the beats in the first 10 s, 57% in the next 10 s, about 74% after that.
* The beats themselves do not change: same beats with and without the repair on 100 s of two songs. The other differences in `scores.json` come from engine work since 2026-12-24.
* Not tested: a real cable.

---

## 4. Architecture Decisions & Trade-offs

* **The page and the effects can see the number change once or twice after a new song:** the alternative is to say nothing for 20 s.
* **Judging a beat after one beat instead of two, without its change of notes,** gained 0.4 points on both sets and needed more code. Left out.
