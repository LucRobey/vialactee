# [2026-12-11] Christmas modes: Christmas Street, then ten more

> **Date:** 2026-12-11
> **Session ID:** `10d9d90f-5a40-4443-a1fa-172a8f7611db`
> **Agent / Model:** Claude Opus 5.5
> **Primary Goal:** Prototype the candy canes and the garland of a Christmas global mode, for the owner to watch.
> **Status:** IN PROGRESS
> **Commits:** none
> **Skills Used:** `vialactee-choreographer` (gate and candidate rules; not a full lab cycle)
> **Skill Friction:** none

---

## 1. Context & Motivation

* The owner asked for a Christmas global mode and chose "Christmas Street": canes on the kick (inner pillars), garland on the beat (top bars), then trees on bass/mids/treble (outer pillars) and bells on the first beat of the bar (rungs).
* The owner allowed steady white stripes for this mode, which Law 4 of the global mode contract forbids. The contract gets the exception when the mode is promoted, not before.

---

## 2. Changes Made

* **[NEW]** [`Christmas_street_mode.py`](../research/choreography/candidates/Christmas_street_mode.py): lab mode, canes and garland. Outer pillars and rungs stay black. Not registered.
* **[NEW]** [`test_choreography_candidate_Christmas_street_mode.py`](../research/tests/test_choreography_candidate_Christmas_street_mode.py): 11 tests.
* **[NEW]** [`songs.py`](../research/choreography/runs/Christmas_street_mode/songs.py): draws September and a drumless song, which have no truth file.
* **[MODIFY]** `research/choreography/clip_server.py`: takes its port from `PORT` when set (8768 was in use by another project).
* **[MODIFY]** `research/choreography/gates.json`, `STATUS.md`: written by the gate.

---

## 3. Verification & Testing

* `pytest -q research/tests tests/governance`: 319 passed.
* Gate: passed. At most 2.5 flashes in one second, 100% of flashes on a real hit (truth feed), 0.73 ms a frame on the PC.
* September, 40 s to 64 s, today's analyzer: 57 kicks heard, 50 climbs, each on the frame of its kick. The 7 others came within 0.34 s of a climb.
* Chanson pour l'auvergnat, 30 s to 54 s, standing in for a carol: the canes climb 28 times, never more than 2.0 s apart; the garland swaps 45 times, never more than 1.7 s apart.
* Not checked: the real installation, the Raspberry Pi, a real carol (none in the library), the owner's eye.

---

## 5. Pitfalls & Lessons Learned

* `utils.heard.PUNCH_GAP_S` (0.34 s) is not enough for flash safety when the punch is a white flash: 3.5 flashes in one second on made-up fast hits. The white jump is limited to one every 0.44 s.

---

## 6. Open Items & Next Steps

* [x] The owner watched Christmas Street and liked it. Asked for many more, fun first, music second (section 7).
* [x] The owner asked for all of them in the real system, with a panel button to show only Christmas modes (section 8).
* [ ] Watch them on the real installation, and measure the frame time on the Raspberry Pi.
* [ ] Christmas Street step 2: outer pillars (trees) and rungs (bells) are still black.

---

## 7. Ten more Christmas modes (same day)

* **[NEW]** `research/choreography/candidates/`: `_christmas.py` (shared base: clock, room coordinates, brushes) and `Santa_train_mode`, `Santa_sleigh_mode`, `Grinch_mode`, `Snowball_fight_mode`, `Snow_globe_mode`, `Christmas_trees_mode`, `Fireplace_mode`, `Northern_lights_mode`, `Advent_calendar_mode`, `Christmas_party_mode` (all in turn, 32 s each). They tell a story in a loop; only the loudness is heard (speed of the story, height of the fire).
* **[NEW]** [`test_choreography_candidate_christmas.py`](../research/tests/test_choreography_candidate_christmas.py): at most 3 flashes a second over a whole loop, lit and moving, dark in silence, same show on every start, under 5 ms a frame on the PC, no array made while drawing.
* **[NEW]** `research/choreography/runs/Christmas_party_mode/`: `look.py` (stills), `clips.py` (clips for the clip page).
* The five-rule gate was not run on these ten: its rule about following the music does not fit them.

---

## 8. In the real system (branch `christmas-antoine`, same day)

* **[NEW]** The eleven modes and their shared base are copied to `modes/` and registered in `config/modes.json` with `"theme": "christmas"`; the lab copies stay. Christmas Party is `"auto_pick": false` (it is already a medley).
* **[NEW]** CHRISTMAS ONLY button and key `C` in the SHOW CONTROL panel: command `set_christmas_only` (`core/PanelCommands.py`), filter in `core/TransitionBridge.py`, state sent back to the panel in the `transition_state` packet.
* Two traps handled. The picker queues its choice before the beat, so a choice made before the click could bring another mode: `apply_orders` refuses it. Automatic transitions start the segments one after the other, so the stories would drift apart: a late segment plays the time it missed on its first frame.
* **[NEW]** [`test_christmas_modes.py`](../tests/test_christmas_modes.py). Checked too with the real panel program driving the real show over UDP (made-up listener, no sound): on, six changes, all Christmas, off.
* Not checked: the real installation and the Raspberry Pi.

---

## 9. Four more, straight into the real system (same day)

* **[NEW]** `modes/`: `Christmas_stars_mode` (the owner's idea: Shining Stars in red, green and white), `Christmas_tree_meter_mode`, `Candles_mode`, `Rudolph_mode`. Fifteen Christmas modes now; Christmas Party plays the fourteen others.
* Over 65 s of made-up music, at most 3.0 flashes in one second (Christmas Tree Meter, the limit is 3).
