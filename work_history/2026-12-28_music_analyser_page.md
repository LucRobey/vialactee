# [2026-12-28] The Music Analyser page on the real engine (part 4 of 5)

> **Date:** 2026-12-28  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Show what the engine hears, and how far each value can be trusted, and choose the sound input from the page.  
> **Status:** IN REVIEW  
> **Commits:** on branch `claude/project-thread-b1fr7y`, for `full-app` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

* Part 4 of the full app. The owner likes this page in the fake app: its look is kept, its made-up values are replaced by the engine's.
* `january` is merged into the branch, because the page shows `vocal_level`, which was not yet in `full-app`.

---

## 2. Changes Made

* **[NEW]** [`core/MusicView.py`](../core/MusicView.py), [`core/SoundInput.py`](../core/SoundInput.py), [`core/MusicCommands.py`](../core/MusicCommands.py): what the page asks for, and the choice of the sound input.
* **[NEW]** `app/river.js`, `app/music.css`, `app/signals.js`, **[MODIFY]** `app/pages/music.js`: the page.
* **[MODIFY]** [`connectors/Local_Microphone.py`](../connectors/Local_Microphone.py), [`connectors/Computer_sound.py`](../connectors/Computer_sound.py): list the inputs, and change between them without stopping the show.
* **[MODIFY]** [`research/scoreboard/status.py`](../research/scoreboard/status.py): also writes `app/signals.js`, so the page and the scoreboard never tell different scores.
* **[NEW]** [`tools/music_trial.py`](../tools/music_trial.py), [`tests/test_music_page.py`](../tests/test_music_page.py).

---

## 3. Verification & Testing

* `python tools/music_trial.py` (real browser, 3 known songs, live input): 12 of 12 in the last run, 11 of 12 in the run just before with the same code. The miss was one song, Sugar: 4 points under the engine's own beat, limit 2. On that song the engine itself finds 76 to 82 of 100 beats.
* The values in the table are the engine's: 3,792 compared, 0 different.
* Full automatic tests on Linux, Python 3.12: 977 passed. `python tools/app_trial.py`: 19 of 19.
* On the owner's Windows PC, before the list of devices was shortened: 12 of 12, 94 tests, `app_trial` 19 of 19. The check of the page against the engine passed just at its limit (95 of 100 beats shown, limit 95).
* The list of devices had 12 names there, most of them Windows' own doubles. Only those that the engine opens are listed now.
* Not tested: real music through "What this computer plays" (it opens), a real aux or USB cable, a real phone.

---

## 4. Architecture Decisions & Trade-offs

* **The coming beat is told in advance:** the news is about 0.1 s old when it reaches the page, so the page draws the beat at its own moment.
* **A beat told more than 90 ms late does not make the heart jump:** it only keeps its line. The settled part of the songs went from 94 to 97 right beats of 100.
* **The sound input belongs to the computer**, so it is not in the setup of a chandelier.

---

## 5. Pitfalls & Lessons Learned

* With a live input, `bar_position` is always 1. It works with the 5 s look-ahead. This was there before, also in `january`. The page shows the place in the bar as not known.

---

## 6. Open Items & Next Steps

* [ ] The owner tries the page with 3 known songs.
* [ ] Repair `bar_position` with a live input (music lab).
