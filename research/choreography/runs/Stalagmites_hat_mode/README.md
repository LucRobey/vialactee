# Stalagmites and the heard hi-hat (2026-12-27)

Question: should the canopy sparkle on `hat` instead of any sharp rise over 6.5 kHz? **Answer: no, the difference hardly shows.**

| Whole songs, 20 tracks, bursts of sparkles | Today | Hi-hat only |
|---|---|---|
| Bursts | 16,068 | 12,610 |
| With no metal behind them (no drum tool hears a hi-hat, a ride or a crash there) | 23% | 8% |
| Hi-hats both drum tools hear that get a burst | 90% | 90% |

(`count_sparkles.py`, `sparkles.json`.) On songs with almost no hi-hat the canopy goes nearly dark: 772 bursts become 14 in Bohemian Rhapsody.

**The owner's blind choices** (`verdicts.jsonl`, 2026-12-27):

| Clip | Chosen |
|---|---|
| Bohemian Rhapsody 4:08 | today |
| You Know I'm No Good 2:00 | hi-hat, then "no real difference" on a second look |
| Another One Bites The Dust 0:44 | no real difference, twice |
| Roadgame 0:56 | no real difference |

**Decision proposed:** Stalagmites keeps its rule and gets no new setting.

Clips (`build.py`, `serve.py`): You Know I'm No Good 2:00, Another One Bites The Dust 0:44, Bohemian Rhapsody 4:08, Roadgame 0:56, passed through
the flash limit of Light Guard. The first, second and fourth are the 24 s with the most sure hi-hats; the third is the passage used for the snare.

**Not passed:** the lab's gate. Without the flash limit it reaches 6 flashes a second, and it fails rule 4 (tied to the music), as today's
Stalagmites and its snare versions do for the flashes.
