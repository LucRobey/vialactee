# [2026-12-28] The five parts of the full app, joined

> **Date:** 2026-12-28  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Make parts 2 to 5 (pull requests 23, 24, 22 and 25), built side by side, work as one app.  
> **Status:** COMPLETED  
> **Commits:** on branch `claude/project-thread-7z3aqy`, merged into `full-app` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The four parts were each tested alone. The owner tried them together, in one app, and accepted each of them.

---

## 2. Changes Made

Faults that Git did not show, because the lines did not touch:

* **[MODIFY]** [`core/ChandelierSegments.py`](../core/ChandelierSegments.py), [`core/Decks.py`](../core/Decks.py): each deck makes its strips from the open chandelier, no longer from the old file. The crossfader follows a strip wired backwards (AXIOM-03).
* **[MODIFY]** [`core/ScenePlay.py`](../core/ScenePlay.py), [`core/SceneCommands.py`](../core/SceneCommands.py): each deck has its own scene player. `scene_play` comes in with the fade of the desk and pauses the Cue List. A scene that waits on the hidden deck can be deleted.
* **[MODIFY]** [`core/ChandelierCommands.py`](../core/ChandelierCommands.py): after a change of zones, the scenes on both decks follow.
* **[MODIFY]** [`tests/test_storage_places.py`](../tests/test_storage_places.py): the shared test helper covers both decks.
* **[MODIFY]** [`tools/desk_trial.py`](../tools/desk_trial.py): see section 5.
* **[NEW]** [`tools/try_app.py`](../tools/try_app.py) and `try_the_app.bat`: the whole app on simulated lamps, by a double-click.
* `show_memory/guard.json` is no longer in Git.

---

## 3. Verification & Testing

* Trials on the joined app, simulated NEBULA. In the cloud and on the owner's PC: `app_trial` 19 of 19, `desk_trial` 9 of 9, `scene_trial` 9 of 9, `chandelier_trial` 16 of 16. In the cloud only: `music_trial` 12 of 12.
* On the owner's PC, the show is back 3.7 to 4.6 s after a forced stop.
* Full automatic tests, Python 3.13 on Linux: 1,683 passed. With Python 3.12, 1,681 passed and 7 speed limits failed while three processors were shared; they pass when run alone.
* Not tested: real lamps.

---

## 4. Architecture Decisions & Trade-offs

* The part that is merged second does not repair the clash alone: one joined branch was repaired, tested and tried, then merged.

---

## 5. Pitfalls & Lessons Learned

* `desk_trial` failed about once in four runs. The flash limit of Light Guard holds back some pictures, so the strips and the deck then differ. With the limit off, 25 of 25 looks were the same, three times. A leak is now judged only on looks that are the same picture.
* A trial stopped from outside can leave Light Guard running, and the next one then finds the ports taken.

---

## 6. Open Items & Next Steps

* [x] The Guide page: see [`2026-12-28_guide_page.md`](2026-12-28_guide_page.md).
* [ ] Everything on the real NEBULA (planned by 10 January), and the failure evening on 17 January.
