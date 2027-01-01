# [2026-12-28] The full app opens on the real engine (part 1 of 5)

> **Date:** 2026-12-28  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Serve the planned app from Light Guard, with the real light, the Storage Places, Master and Blackout, and prepare the saved setup for the four other parts.  
> **Status:** IN REVIEW  
> **Commits:** on branch `claude/project-thread-7z3aqy`, for `full-app` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The owner wants the whole planned app on the real engine before the test on the real NEBULA. `january` stays the safe version; this work goes to `full-app`.
* The pages come from `docs/ideas/fake_app`, which stays a separate drawing, not connected to anything.

---

## 2. Changes Made

* **[NEW]** [`app/`](../app/): the frame, the five pages (Scene List works, the others say they are not built), Preview Output, and the fonts with their licences, so that no internet is needed.
* **[NEW]** [`light_guard/full_app.py`](../light_guard/full_app.py), **[MODIFY]** `page.py`, `wiring.py`, `__main__.py`: the files, the light and the way to the engine, behind the PIN.
* **[NEW]** [`connectors/App_Door.py`](../connectors/App_Door.py), [`core/AppCommands.py`](../core/AppCommands.py): the engine's side.
* **[NEW]** [`core/SetupStore.py`](../core/SetupStore.py): the saved setup, one file for each chandelier.
* **[NEW]** [`docs/contracts/app_contract.md`](../docs/contracts/app_contract.md): the rules shared by parts 2 to 5.
* **[NEW]** [`tools/app_trial.py`](../tools/app_trial.py), [`tests/test_full_app.py`](../tests/test_full_app.py).

---

## 3. Verification & Testing

* `python tools/app_trial.py`, in the cloud, simulated NEBULA: 19 of 19. The preview was equal to the received light in 20 of 20 pictures for each of the 6 Storage Places. Engine killed twice: back in 0.7 s and 0.6 s (limit 10 s).
* The app was looked at in Chromium, 1366 x 768 and as an iPhone 13.
* Full automatic tests, Python 3.13 on Linux, on 3 processors at once: 1,434 passed, 6 failed. Five were speed limits that pass when run alone (the processors were shared); the sixth, a wrong folder name in a document, is corrected and passes.
* Not tested: Windows, a real phone, real lamps.

---

## 4. Architecture Decisions & Trade-offs

* **Light Guard serves the app, not the engine:** the page, Master and Blackout stay when the engine is stopped, and there is one PIN.
* **The preview is the light sent, not the light drawn:** it shows Master, Blackout and the flash limit as the lamps get them.
* **Ordinary questions twice a second instead of a WebSocket:** Light Guard has only Python's own web server, and nothing has to be repaired after a restart.

---

## 5. Pitfalls & Lessons Learned

* A killed engine answers again after about half a second in the cloud. A test that waits a fixed time and then expects silence is wrong; compare the process numbers instead.

---

## 6. Open Items & Next Steps

* [ ] The owner tries part 1 on the PC and the phone.
* [ ] Parts 2 to 5: Scene List and Builder, Decks and Cue List, Music Analyser, any chandelier.
