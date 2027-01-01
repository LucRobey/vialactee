# 2026-12-29 The "who is playing" family: 17 lab modes and 13 show prototypes

> **Date:** 2026-12-29  
> **Session ID:** `session_017gQnkdY5vWCxZm5AB1bfrT`  
> **Agent / Model:** Claude  
> **Primary Goal:** Build the 25 ideas that use the new analyzer signals, and the 5 upgrades, so that the owner can see what they look like.  
> **Status:** COMPLETED (first look; the owner has not chosen yet)  
> **Commits:** on branch `claude/project-thread-7mph4e` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The analyzer now says who plays, how loud the singer is, which chord sounds and where the snare falls. The owner asked for ideas that use this, then: "You can build them all and we'll see what they look like."
* Nothing here runs on the installation: no file of `modes/`, `config/` or `core/` changed.

---

## 2. Changes Made

### Lab modes
* **[NEW]** `research/choreography/kit.py`: shared parts. Every signal has a fallback, two hits of one mode never punch too close, drawing creates no array.
* **[NEW]** `research/choreography/candidates/`: six room effects (`The_band`, `Chord_shapes`, `The_bounce`, `Spotlight`, `The_tide`, `Daylight`), six local modes (`Layer_cake`, `Rally`, `Groove_loop`, `Chord_road`, `Singers_lantern`, `Slingshot`).
* **[NEW]** five copies of today's modes with one rule changed: `Metronome_bar`, `Middle_bar_snare`, `Hyper_strobe_drums`, `Shining_stars_layers`, `Bary_rainbow_bright`.

### Shows
* **[NEW]** `research/choreography/shows/stage.py`: draws several shows during one pass of a song, and passes the result through the flash limit of Light Guard, as the installation does.
* **[NEW]** `shows/transitions.py` (5), `shows/ideas.py` (8), `shows/programme.py` (what to film), `shows/film.py` (clips with music, never committed).
* **[NEW]** `research/tests/test_choreography_shows.py`.
* **[MODIFY]** `research/choreography/BACKLOG.md` (C16, C17), `research/choreography/README.md`.

---

## 3. Verification & Testing

* **Command**: `python -m pytest -q`
  * **Result**: 1467 passed; 2 failures and 28 errors came from a missing sound library (PortAudio) in the container; with it installed, those files pass too (146 passed with the new tests).
* **Flashes before Light Guard**: 80 s of four songs (06, 10, 12, 20), counted on the whole room and on each third of its height. 27 of the 30 stay at 3 a second or under. Three go over before Light Guard: `Same_chorus_same_picture` and `Everyone_has_a_seat` (up to 4) and `Shining_stars_layers` (3.5 on Bohemian Rhapsody; the mode of today 5.5). In the 30 films, after Light Guard, none goes over 3.
* **Speed**: 0.2 to 1.5 ms a frame for a mode on the whole room in the cloud container, up to 5 ms for `Same_chorus_same_picture`, which draws six modes at once. Not measured on the installation's computer.
* **By eye**: stills and time strips of every item were looked at. Nobody has judged them in the room.

---

## 4. Architecture Decisions & Trade-offs

* **The kit stays in the lab.** A mode that the owner keeps will need the parts it uses moved to `utils/`.
* **Shows are prototypes.** The mode master cannot hold a transition open, or mix modes strip by strip, the way these do. Each one kept needs its own work in `core/` or `transitions/`.
* **Looking ahead is simulated.** The song is played twice and the first pass is the future. See C17.

---

## 5. Pitfalls & Lessons Learned

* `listener.signals` and `listener.analyzer.signals` are the same record, already delayed. There is no early copy to read.
* `Shining_stars_mode`, as it is today, passed 5.5 flashes a second on three songs and 6 on one, before Light Guard.
* Coloring chords by closeness in harmony makes the chords of one song look alike. The root in semitones gives clearly different hues.

---

## 6. Open Items & Next Steps

* [ ] The owner says which ones to keep.
* [ ] The gate and a nomination for those (`check_mode.py`, `nominate.py`).
* [ ] For the shows that are kept: how they fit in the mode master and the transition code.
