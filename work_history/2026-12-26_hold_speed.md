# [2026-12-26] The beat holds one speed

> **Date:** 2026-12-26  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** The beat stops jumping between full and half speed inside a song.  
> **Status:** IN REVIEW  
> **Commits:** on branch `claude/project-thread-qqphth` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

With real sound on the owner's PC, "Jessie's House" by Findlay (143 BPM, the owner's figure) was read at about 140 for 9 s, then at 71: the rule for slow songs heard at double speed (2026-12-04, 2026-12-09) halves it. Two minutes of each of 69 songs, live road: 16 are halved most of the time, and 17 jump between the two speeds 4 times or more. No limit on the fit of the half tempo separates slow songs (0.57 to 0.74) from fast ones (0.67 to 0.92). The owner chose to hold one speed longer, knowing that Jessie's House stays halved.

## 2. Changes Made

* **[MODIFY]** [`music/TempoOctaveJudge.py`](../music/TempoOctaveJudge.py): the answers of the sweeps are averaged over 10 s; halved above 0.7, full again below 0.3 or under 125 BPM.
* **[MODIFY]** [`music/BeatPlanner.py`](../music/BeatPlanner.py), [`music/LiveBeatPlanner.py`](../music/LiveBeatPlanner.py): they follow that choice and no longer average it themselves, so the reported tempo and the beats agree. The live planner also keeps the half it chose before its first beat; with two equal halves it could wait for ever.
* Tests in `tests/test_tempo_octave_judge.py`; [`docs/architecture/rhythm_engine.md`](../docs/architecture/rhythm_engine.md).

## 3. Verification & Testing

| | Before | After |
|---|---|---|
| Jumps, 69 songs, 105 s each | 243 | 60 |
| Songs with 4 jumps or more | 17 | 6 |
| Live beat, 20 known songs | 92.3 | 92.3 |
| Live beat, 10 new songs | 76.8 (2 under 65) | 76.7 (3 under 65) |
| Live beat, DJ mix | 91.0 | 91.0 |
| Beat with the 5 s look-ahead, the 8 songs that can be halved | 90.8 | 90.8 |

`python -m pytest -q` on Linux, with `january` joined: 1,396 passed, 4 speed limits failed while the tests ran side by side. Alone, three pass; the fourth (Extending Waves, 0.21 ms for 0.20) fails the same way on `january` without this change, on this slower machine. Not run on Windows yet.

Song by song it moves both ways: Come Together 84 to 88, Je l'aime a mourir 57 to 61, Tous les cris 66 to 60, Hotel California 89 to 87.

## 4. Architecture Decisions & Trade-offs

* First version: averaged over 15 s, limits 0.6 and 0.3, and a quick first choice. It jumped 72 times and the live beat lost 0.2 (known) and 1.0 (new).
* The setting was chosen on the 20 known songs. The 10 new ones only checked it.

## 5. Open Items & Next Steps

* [ ] Really fast songs are still halved: Jessie's House, Mr Bobby, Piece of My Heart, Bohemian Rhapsody. Telling them from slow songs needs another clue (work list M21).
* [ ] The archived run `2026-12-09_beat_misses` imports a constant that is gone (`HALF_SHARE`): it needs the code of its day.
