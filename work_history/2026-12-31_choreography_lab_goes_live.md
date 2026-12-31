# 2026-12-31 The choreography lab plays live sound, and the 30 ideas follow

> **Date:** 2026-12-31  
> **Session ID:** `session_017gQnkdY5vWCxZm5AB1bfrT`  
> **Agent / Model:** Claude  
> **Primary Goal:** Live sound by default in the choreography lab, and the "who is playing" ideas adapted to it.  
> **Status:** COMPLETED (the owner has not chosen yet)  
> **Commits:** on branch `claude/project-thread-7mph4e` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The owner, 2026-12-30: "by default, we consider that there is no look ahead", with the look-ahead kept as an option. The first films of the 30 ideas had been drawn with it, and two ideas (`The_promise`, `The_voice_walks_in`) read the future.
* Nothing of `modes/`, `config/`, `core/` or `music/` changed.

---

## 2. Changes Made

* **[NEW]** `research/choreography/playback.py`: how a song is played. Live: the analyzer gets only samples already played, one tick late for the sound card, and its light appears 5 ticks (0.08 s) later. `render.py`, the gate, the clips and `shows/` all use it. `lookahead_s=5.0` gives the old way.
* **[MODIFY]** `kit.py`: `SnareAhead` and `Floor`.
* **[MODIFY]** `The_promise`: the thread grows with the wait and only the kick closes it. `The_voice_walks_in`: the first note opens a pillar, the room follows on the next first beat of a bar. `The_floor_comes_back`, `Earned_light`, `Change_one_thing`, `The_round`, `The_tide`, `Slingshot`: `Floor` instead of `breakdown`. `Chord_shapes`, `Chord_road`: change as soon as the chord is known, with a slower slide.
* **[MODIFY]** `shows/programme.py`: passages and texts checked against the live films. Tests, README, BACKLOG (C17 parked, C18, C19).

---

## 3. Verification & Testing

Measured on songs 01, 02, 06, 08, 09, 10, 14, 19, at the lamps, against `research/truth`:

| Signal | As the analyzer gives it live | In the lab now |
|---|---|---|
| snare within 60 ms | 0 to 10% (0.23 s late) | 70 to 93% on seven songs, 59% on Plastic People (65% with the look-ahead) |
| first beat of the bar | counted wrong most of the time on 09, 14, 19 | the count of the truth on 73 to 100% of the beats of 01, 08, 09, 10, 14, 19 (from 0:30 to 2:30); 68% on 06, 46% on 02 |
| the kick returns after a break | `breakdown` ends about 2 s late | 0.1 to 0.4 s after the kick (10, 19, 09) |
| kick, beat | on time (guessed by the analyzer) | unchanged |
| chord, voice level | 0.45 s, 0.35 s late | the same: they can't be guessed. Guessing the chord from the loop of the song was tried and gains nothing |

* **A test proves there is no future**: two songs that differ only after 4 s give the same light for 4 s.
* **Flashes before Light Guard**, 80 s of songs 06, 10, 12, 20: at most 4 a second (`Same_chorus_same_picture`, `Everyone_has_a_seat`, `Shining_stars_layers`), 3.5 for `Metronome_bar`, 3 or under for the others. In the 30 films, after Light Guard, none goes over 3.
* Not tested: a real microphone, a real room, real lamps.

---

## 4. Architecture Decisions & Trade-offs

* The repairs live in the lab because `music/` changes need the owner's yes. See C18.
* `Floor` can take a lone deep hit after 4 s without any for the return of the kick (Plastic People at 1:28 and 3:31). The light then lands and leaves again. Waiting for a second hit would make every true return half a second later.

---

## 5. Pitfalls & Lessons Learned

* `tools/choreography_probe.step_listener` centres its window: called with the current sample it hears 46 ms of future sound.
* With both delays at 0, `bar_position` looks right in tests. The mistake shows only once the delays are the real ones.

---

## 6. Open Items & Next Steps

* [ ] The owner says which ideas to keep.
* [ ] The owner says yes or no to the three repairs in the analyzer (C18).
