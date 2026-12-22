# [2026-12-22] Storage Places and AUTO layers in the engine

> **Date:** 2026-12-22  
> **Session ID:** project thread "build a presentation app"  
> **Agent / Model:** Claude  
> **Primary Goal:** Step 1 of the future app: a saved place says what may play and where, and the algorithm stays inside it.  
> **Status:** COMPLETED  
> **Commits:** see `git log` on `claude/project-thread-j7jld2` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

The owner chose the MADRIX-like layout with Deck A, Deck B and the Storage grid ([`frontend_spec_v4.html`](../docs/ideas/frontend_spec_v4.html)) and approved step 1 with two checks:

1. One hour of replay on a place that allows 4 effects never shows a fifth.
2. A layer with a named effect never changes over 200 draws.

Work happens in its own folder and branch, started from `main`.

---

## 2. Changes Made

* **[NEW]** [`core/StoragePlaces.py`](../core/StoragePlaces.py) and [`config/storage_places.json`](../config/storage_places.json): places, their layers, reading the file, and the translation into the sector's new door. `Free` (no limits) is built in and plays at startup.
* **[NEW]** [`transitions/layers.py`](../transitions/layers.py): narrows the compiled policy to the layers.
* **[MODIFY]** [`transitions/casting.py`](../transitions/casting.py): named effects are pinned without counting in `maxDifferentModes`. When no draw satisfies every rule, the fallback stays inside the list.
* **[MODIFY]** `transitions/api.py`, `service.py`, `manager.py`, `policy.py`: `LayerSpec` and `set_layers`.
* **[MODIFY]** [`core/PanelCommands.py`](../core/PanelCommands.py), `core/CommandRouter.py`, `core/Mode_master.py`: command `start_storage_place` for the desktop panel and the web socket, `storagePlace` and `storagePlaces` in the state snapshot.
* Docs: transition contract, wire protocol, orchestrator, configuration schemas, interface proposal.

---

## 3. Verification & Testing

* [`tests/test_storage_places.py`](../tests/test_storage_places.py): 16 tests, on the real `Mode_master`, segments and transition sector. The drawing code is replaced by a stub, the music is made up, at 10 frames a second.
* Same first check on real music, once, not in the suite: 12 runs of 5 minutes over songs from `assets/musics`, real analyzer, real drawing, 30 frames a second. 60 minutes, 234 changes, 0 frames outside the place. Half the runs used four allowed effects on the whole room, half used a named effect on the pillars.
* Ten deliberate faults put in the code one at a time: each makes at least one test fail.
* Without a place, 3,000 seeded draws give the same result as before the change, byte for byte.
* Full suite: see section 5 for the one failure that is not ours.

---

## 4. Architecture Decisions & Trade-offs

* **The rules file is compiled whole, then narrowed.** Removing modes before compiling rejects any rule that names a removed mode.
* **The person's list wins over a `forbid` rule.** A rule steers the draw inside the list. If it leaves nothing, the best matching effect of the list plays.
* **Room effects need a single layer on the whole room**, and a list cannot mix them with the others, because the draw works in one scope at a time.
* **Changing scope by hand leaves the place.** An effect picked by hand on a named layer lasts until the next draw.

---

## 5. Pitfalls & Lessons Learned

* `test_relative_links_resolve` fails in any fresh checkout: `docs/README.md` links to `archive/playground/`, which is ignored by git and so exists only in the owner's main folder.
* `test_axiom_01_frame_execution_time` can fail when the suite runs in several processes at once. It passes alone.

---

## 6. Open Items & Next Steps

* [ ] Measure the cost of starting a place on the Raspberry Pi. It took 2 to 5 ms on the owner's PC.
* [ ] The place playing is not remembered after a restart: the engine comes back on `Free`.
* [ ] Creating and saving places from the app, with the main window (step 2).
