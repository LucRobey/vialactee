# 2027-01-01 The owner's choice from the choreography lab enters the show

> **Date:** 2027-01-01  
> **Session ID:** `session_017gQnkdY5vWCxZm5AB1bfrT`  
> **Agent / Model:** Claude  
> **Primary Goal:** Move the 15 ideas the owner chose from the films into the show program.  
> **Status:** IN REVIEW (never tried on the real lamps or the Raspberry Pi)  
> **Commits:** on branch `claude/project-thread-7mph4e` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

* Owner, 2027-01-01, after watching the 30 films: "I like 1, 3, 6, 7, 8, 9, 10, 11, 21, love 22 and all the upgrades". Read as: put these in the show, leave the others in the lab.

---

## 2. Changes Made

* **[NEW]** `modes/Kit_mode_base.py`: the shared parts of these modes, moved from `research/choreography/kit.py` (which now re-exports them).
* **[NEW]** Global Modes: `The_band_mode`, `The_bounce_mode`, `Daylight_mode`, `Change_one_thing_mode`. The last was filmed as a transition, but it holds its own pictures for minutes, so in the show it is a Global Mode. Its strips share one story, so they change together.
* **[NEW]** local modes: `Layer_cake_mode`, `Rally_mode`, `Groove_loop_mode`, `Chord_road_mode`, `Singers_lantern_mode`.
* **[MODIFY]** the five upgrades replace today's rule under the same name: `Metronome_mode`, `Middle_bar_mode`, `Hyper_strobe_mode`, `Shining_stars_mode`, `Bary_rainbow_mode`.
* **[NEW]** transition `one_strip_per_bar` (`transitions/walk.py`): one timed change in five, on a groove whose bar is known, or on request.
* **[MODIFY]** `modes/Mode.py`, `music/Listener.py`: `FRAME_DT` and `frame_dt`. `listener.dt` is one analyzer tick (1/60 s) while the display draws 30 frames a second, so modes that count with `self.dt` ran at half speed in the installation. The 14 modes above now get the true time. All other modes are unchanged: the owner knows them at their present speed.
* **[MODIFY]** `config/modes.json`, `config/storage_places.json` (the two Test Day places also play the new modes), catalog, contracts, `tools/choreography_matrix.py` (a synthetic `listener.signals` for modes led by it), `utils/driver_mute.py`.

---

## 3. Verification & Testing

* The real display loop (`Mode_master`, 30 FPS, live microphone path, Light Guard on), 14 modes, 14 s of each of four songs: none broke, all lit, never more than 3 flashes in one second.
* `one_strip_per_bar` in the same loop: 11 strips changed one by one, about 1.9 s apart, one each bar.
* New tests: `tests/test_change_one_thing.py`, `tests/transitions/test_one_strip_per_bar.py`, and the frame time in `tests/test_mode_master_display_frame.py`.

---

## 4. Known limits

* Watched only as films. The signals these modes read are not all rated by the owner.
* Before Light Guard, Shining Stars reached 4 flashes a second and Metronome 3.5 on long stretches; Light Guard must stay on.
* None went through the lab's gate or a blind comparison.
