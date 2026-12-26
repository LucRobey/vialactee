# Stalagmites and the heard snare (2026-12-26)

Question: should the blue bars follow `snare` instead of any sharp rise from 1.8 to 5 kHz?

| Whole songs, 20 tracks, bars of at least half a pillar | Today | Snare only |
|---|---|---|
| Blue bars with no snare behind them | 52% | 15% |
| Snares both drum tools hear that get a bar | 82% | 87% |

(`count_bars.py`, `bars.json`, `stalagmites_blue_bars.png`.)

**The owner's blind choices** (`verdicts.jsonl`), on clips passed through the flash limit of Light Guard:

| Clip | Shown | Chosen |
|---|---|---|
| Bohemian Rhapsody 4:08, first round | snare, today, snare 83 ms late | today |
| Bohemian Rhapsody 4:08 | snare, mixed, today | today |
| Another One Bites The Dust 0:30 | mixed, today, snare | snare |
| Roadgame 0:52 | today, snare, mixed | today |
| Plastic People 4:38 | mixed, today, snare | snare |

In the owner's words, today's version won the first round for "the extra movement and it looked cleaner"; the 83 ms delay is
"not bothering at all". Four songs are too few for a rule.

**Decision:** Stalagmites keeps its rule; a setting `follow_snare`, off by default, gives the other one. The mixed version is dropped.

**Not passed:** the lab's gate. Without the flash limit, today's Stalagmites and the first two test versions reach 7 flashes a second
in one third of the installation, and the two test versions fail rule 4 (tied to the music) on some passages. The mixed version was never gated.

Tools: `build.py` makes the clips (as edited for the second round), `serve.py` shows them, `check_setting.py OLD_FILE` compares the setting
with the mode as it was and with the lab version: no value differs on the four passages.
