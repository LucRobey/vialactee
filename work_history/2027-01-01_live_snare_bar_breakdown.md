# 2027-01-01 Live sound: the snare on time, the bar counted right, the break heard sooner

> **Date:** 2027-01-01  
> **Session ID:** `session_017gQnkdY5vWCxZm5AB1bfrT`  
> **Agent / Model:** Claude  
> **Primary Goal:** Move three repairs, found while the choreography lab went live, into the analyzer.  
> **Status:** COMPLETED (not tried with a real microphone or lamps)  
> **Commits:** on branch `claude/project-thread-7mph4e` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

* Owner, 2027-01-01: "yes let's fix them", about three faults of live sound: the snare lit 0.23 s late, a break and its end noticed 2 to 4 s late, the first beat of the bar counted wrong once `led_latency` is set (BACKLOG C18 of the choreography lab).

---

## 2. Changes Made

* **[MODIFY]** `music/BarPositionSignal.py`: a live beat is sent before its sound is heard (`LiveBeatPlanner._lead`); the evidence of the beat is now measured that much later (`early_s`), where its drum is.
* **[NEW]** `music/LiveSnare.py`: the next snare is guessed from the snares 2, 4, 8 and 16 beats before, with the guesser of `music/LiveKick.py` (split into `next_hit` and `guess_from`).
* **[NEW]** `music/LiveBreakdown.py`: `breakdown` also follows the deep sound of the kick (`band_sub`), known at once.
* **[MODIFY]** `music/MultiBandOnsetAudioAnalyzer.py`: takes the live classes when the look-ahead is under 1 s.
* **[NEW]** `research/scoreboard/live_signals.py`: scores the three at the lamps, through the real microphone path.
* **[DELETE]** the copies of these repairs in `research/choreography/` (`SnareAhead`, `_bar_after_the_beat`, the deep-sound part of `Floor`). The 30 films were made again.

---

## 3. Verification & Testing

Live, with the sound card and lamp delays, before then after:

| | open songs | check songs |
|---|---|---|
| `snare` within 50 ms (F1) | 4.8 to 74.7 | 2.4 to 76.0 |
| `bar_position`, share of beats | 26.0 to 76.8 | 39.9 to 77.7 |
| `breakdown`, share of the time | 84.7 to 90.2 | 77.8 to 80.4 |
| end of a break after the kick is back (median) | 1.9 to 0.1 s | 2.0 to 0.1 s |

* Settings were chosen on the open songs. The check songs were looked at once before the last change of `LiveBreakdown` (`PROVE_S`), so their `breakdown` figure is not fully blind.
* With the 5 s look-ahead every recorded signal was identical on the 20 songs.
* Full suite: 1586 passed. New: `tests/test_live_snare_bar_breakdown.py`.

---

## 4. Known limits

* The return is not always heard at once. Of the 19 returns scored, 14 came within 0.4 s; the others took 1.3 to 3.3 s, and two in Sucker for Pain 13 and 29 s. A stray deep sound less than 9 s before the return makes it wait for the third hit (the film of `Slingshot`: about 0.8 s).
* More short false breaks: about 8 to 11 starts a song, against 5 to 7. Songs 06 and 20 lose about 3 points; the break of song 08 is still mostly missed.
* The first snares after a pause are not lit: nothing to guess from. Palladium has too few snares to score.
* `hat` has the same lateness with live sound (0.23 s). Not touched: not part of what was approved.
