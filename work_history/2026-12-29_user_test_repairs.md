# [2026-12-29] The 12 repairs from the test with 30 users

> **Date:** 2026-12-29  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Repair the 12 problems that 30 simulated users found in the full app, each with a test that failed before.  
> **Status:** COMPLETED  
> **Commits:** on branch `claude/project-thread-2ke283`, for `full-app` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

* Thirty agents used the real app on simulated lamps, each with its own evening. Twelve problems were repeated by hand. The owner said yes to repairing these twelve, and tries them before the merge.

---

## 2. Changes Made

| Before | Now | Where |
| :--- | :--- | :--- |
| Plain light during Blackout stayed black | It ends Blackout, also with the key `P` | [`light_guard/light.py`](../light_guard/light.py), `page.py`, `page.html` |
| Run after the end of the list did nothing | It starts again from cue 1 | [`core/CueList.py`](../core/CueList.py) |
| Deleting the cue that plays stopped the list | The next cue starts | `core/CueList.py` |
| A double press on Go jumped a cue | A second Go within 1 s does nothing | `core/CueList.py` |
| After 3 stops in 5 minutes the page promised a restart that never came | It says so, with the button "Start the show again" | `light_guard/page.py`, `app_keeper.py`, `page.html`, [`app/main.js`](../app/main.js) |
| After a night: "Free" and Master at its start value | The last scene and the Master; the rest is forgotten | [`light_guard/show_memory.py`](../light_guard/show_memory.py), `keys_memory.py`, [`core/ShowKeeper.py`](../core/ShowKeeper.py) |
| Another chandelier played the effects of the one before | Each one keeps its last scene, with its own effects | `core/ShowKeeper.py` |
| 10 effects ignored the color list | They stay out of a scene with a color list, and the Scene Builder says it | [`core/SceneDraw.py`](../core/SceneDraw.py), `ScenePlay.py`, `app/pages/builder_scene.js` |
| "Automatic: the music chooses" kept the old colors | The colors of the music come back at once | [`mood/scene_policy.py`](../mood/scene_policy.py), `service.py` |
| "No flash" let a zone locked on Hyper Strobe flash | The algorithm chooses for that zone, and the Scene Builder says it | `core/SceneDraw.py`, `app/pages/builder_scene.js` |
| Silence lit the zones that are Off | They stay dark | [`core/CalmLook.py`](../core/CalmLook.py), `Segment.py` |
| On a tablet, a paused list pushed Blackout off the screen | The bottom line takes two lines, up to 1040 px | [`app/app.css`](../app/app.css) |

* The Guide, `docs/contracts/app_contract.md`, `docs/contracts/mood_contract.md` and `docs/manuals/light_guard.md` say the same.
* **[NEW]** [`tests/test_bottom_line.py`](../tests/test_bottom_line.py), in a real browser; skipped without `playwright`.

---

## 3. Verification & Testing

* The new tests on the code of before: at least one failed for each of the 12. Now `python -m pytest -q`: 1,783 passed.
* The 12 situations again in the real app, in the cloud, on simulated lamps, with the scripts that had shown the faults: all right, with a real absence of 5 min 20 s.
* `tools/desk_trial.py` 9 of 9, `tools/app_trial.py` 19 of 19, `tools/live_trial.py --quick` 22 of 22.
* Not tested: Windows, a real phone or tablet, real lamps.

---

## 4. Architecture Decisions & Trade-offs

* A lock is also kept out by "No flash" and by a color list: one rule everywhere, `SceneDraw.kept_out`. A scene with a color list and only effects with their own colors can no longer play, and says why.
* A stop with `Ctrl+C` counts as a night. A Master at 0 is not kept, or the next evening would start in the dark.
* `test_a_list_changed_while_it_runs` and `test_blackout_wins_over_everything` described the old behaviour and were changed.

---

## 5. Pitfalls & Lessons Learned

* The second press on Go is measured with the clock of the frames, so presses that wait behind a slow frame count as one.

---

## 6. Open Items & Next Steps

* The owner tried it and said yes to the merge on 2026-12-29.
* Found by the same test and not part of this work: see the report "Vialactée: 30 users try the full app".
