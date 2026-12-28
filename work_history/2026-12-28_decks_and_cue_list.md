# [2026-12-28] Deck A, Deck B and the Cue List (part 3 of 5)

> **Date:** 2026-12-28  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Prepare a scene on one deck while the other plays, fade between them, and run an evening from a Cue List.  
> **Status:** IN REVIEW  
> **Commits:** on branch `claude/project-thread-uzpo8p`, for `full-app` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

* Part 3 of the full app. The owner agreed on the test first: Deck B prepared without any lamp changing, five cues in order and on time, a clicked scene pauses the list and Resume continues it, the evening goes on without a page, and the same cue comes back after a crash.

---

## 2. Changes Made

* **[NEW]** [`core/Decks.py`](../core/Decks.py), [`core/CueList.py`](../core/CueList.py), [`core/DeskCommands.py`](../core/DeskCommands.py).
* **[MODIFY]** `core/Mode_master.py`: the segments, the transitions and the mood are those of the deck on stage; drawing moved to `Decks.py`. `EffectGuard.py`, `ShowKeeper.py`, `PanelCommands.py`, `CommandRouter.py` know the two decks.
* **[MODIFY]** `transitions/`: the door `restart_interval()`.
* **[MODIFY]** `light_guard/`: tells the engine when the show is hidden, and passes the light of the decks on.
* **[NEW]** [`app/pages/decks.js`](../app/pages/decks.js), [`app/pages/cues.js`](../app/pages/cues.js), [`app/pages/scene_buttons.js`](../app/pages/scene_buttons.js), [`app/make.js`](../app/make.js), [`app/decks.css`](../app/decks.css); **[MODIFY]** the Scene List, the previews, the bottom line.
* **[NEW]** [`tools/desk_trial.py`](../tools/desk_trial.py), [`tests/test_decks.py`](../tests/test_decks.py), [`tests/test_cue_list.py`](../tests/test_cue_list.py).
* **[MODIFY]** [`docs/contracts/app_contract.md`](../docs/contracts/app_contract.md), section 6: messages and saved shapes.

---

## 3. Verification & Testing

* `python tools/desk_trial.py`, in the cloud, simulated NEBULA: 9 of 9. Light of the hidden deck on the strips: 0.00 %. Cues at most 0.04 s off. Engine killed twice: back in 0.7 s on the same cue.
* Two decks, without music: 0.47 ms for each picture, 0.68 ms at the 99th percentile (budget 16.5 ms). Loading a scene: 3.5 ms at most.
* The pages in Chromium, 1440 x 900, 1366 x 768 and as a phone of 390 x 844. A list started from the page went on 20 s after the browser was closed.
* Not tested: Windows, a real phone, real lamps.

---

## 4. Architecture Decisions & Trade-offs

* **Two whole decks, not one with two pictures:** a hidden scene keeps living, its previews are true, and a fault on one deck does not touch the other.
* **The hidden deck keeps its look:** its effects change only when a person asks, so what was prepared is what comes on stage.
* **The crossfader by hand is a plain mix;** the fade types are for Auto Fade, cues and clicked scenes.
* **The clock of a cue waits during Blackout and Plain light:** nobody sees the show then.
* **Left out, to keep it simple:** shuffle, Freeze, timelines, scheduling.

---

## 5. Pitfalls & Lessons Learned

* Two trials at once disturb each other (fixed ports): the forced stop then took 11.7 s instead of 0.7 s.
* Comparing pictures by likeness alone gives false alarms on dim pictures. Measuring the light on lamps lit only by the hidden deck does not.

---

## 6. Open Items & Next Steps

* [ ] The owner tries it on the PC and the phone.
* [ ] Put it together with the Scene Builder: scenes made by a person in the buttons and the cues.
