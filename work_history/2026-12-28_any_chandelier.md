# [2026-12-28] Any chandelier (part 5 of 5 of the full app)

> **Date:** 2026-12-28  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Draw any chandelier in the app, and let every effect, Light Guard and the patch follow it.  
> **Status:** IN REVIEW  
> **Commits:** on branch `claude/project-thread-3ilfn1`, for `full-app` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The engine knew two chandeliers, wired from the bottom up, and 7 effects named their strips. The app is for any buyer.
* The owner approved the plan, its test and the change of AXIOM-03.

---

## 2. Changes Made

* **[NEW]** [`config/chandeliers.py`](../config/chandeliers.py): the only reader of the drawings. **[MODIFY]** AXIOM-03 and its test.
* **[NEW]** [`utils/room.py`](../utils/room.py): the role of each strip, from positions. Bar Clock, Construction, Flip-Flop, Mosaic, Negative Space, Stalagmites and Tableaux use it, and the effects with a fixed middle.
* **[NEW]** [`core/ChandelierSegments.py`](../core/ChandelierSegments.py): a strip wired from the top or from the right is turned over once.
* **[NEW]** [`core/ChandelierCommands.py`](../core/ChandelierCommands.py), [`app/pages/chandelier.js`](../app/pages/chandelier.js), [`app/pages/chandelier_map.js`](../app/pages/chandelier_map.js): the page.
* **[NEW]** [`light_guard/chandelier.py`](../light_guard/chandelier.py): Light Guard changes its lamps, the preview and the patch while the light goes on. "Show it on the lamps".
* **[NEW]** [`tools/chandelier_trial.py`](../tools/chandelier_trial.py), [`tests/test_any_chandelier.py`](../tests/test_any_chandelier.py), [`tests/test_guard_chandelier.py`](../tests/test_guard_chandelier.py), [the manual](../docs/manuals/chandelier.md).

---

## 3. Verification & Testing

* **The agreed test** (`python tools/chandelier_trial.py`, simulated NEBULA, in the cloud): 16 of 16. All 29 effects run on the strip of 60 LEDs, on 6 invented strips and on the living room without an error, and each strip lights at its place.
* **The living room looks the same:** 29 effects, 900 pictures each, compared with `full-app` before this work, on the full and the small drawing: no difference.
* **The older trials:** `tools/app_trial.py` 19 of 19, `tools/patch_trial.py` all passed.
* **Not tested yet:** luc's Windows PC, a real NEBULA. The warning of the page above the limits of the controller was not seen in a browser; only the limits that it uses are tested.

---

## 4. Architecture Decisions & Trade-offs

* **Other strips start the engine again, zones do not.** Segments, effects and hardware are made once at the start; making them again live would be a second way to do the same thing. The restart takes about a second in the cloud and Light Guard gives plain light meanwhile.
* **Light Guard reads the files itself** instead of being told by the engine, so it is right after any restart of either.
* **A chandelier without the three families still gets them:** a curtain or one strip alone is cut in thirds, shelves are shared from the floor to the top. Otherwise Bar Clock or Negative Space would have nothing to say.
* **The two drawings of the app keep their typed facts** (`middle`, `room`, `column`, tags), because the owner's living room must not change.

---

## 5. Pitfalls & Lessons Learned

* `.map text` of the fake app's sheet wins over the attribute `font-size`: sizes in the drawing are given as a style.

---

## 6. Open Items & Next Steps

* [ ] The owner tries the page on the PC.
* [ ] Copying a scene from one chandelier to another is left for later.
