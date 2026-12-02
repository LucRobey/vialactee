# Proposal to the owner: `kick` (run `2026-12-01_kick_false_alarms`, 2026-12-01)

## What is proposed
The installation takes many bass notes for kick drums: on Another One Bites The Dust, Genesis or You Know I'm No
Good, the lights punch on bass notes between the kicks, and in quiet intros (Sucker for Pain, Roadgame) a few soft
thumps are enough to say "the kick is here". The change adds one test to the kick finder: a kick drum dies away fast,
a bass note keeps sounding. Each kick is confirmed only if, 150 ms later, the bass has fallen to 70% or less of its
level at the hit. On the ten songs I tuned on, the finder keeps nearly all real kicks (84% found, was 86%) and what it
reports becomes much more often a real kick (82%, was 71%). Because "kick present" and "no beat" are built from the
same kicks, both get better too, without being touched.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `kick` | 84.7 | 81.5 (production 75.2) | 87.2 |
| `kick_present` | 89.1 | 88.3 (production 81.0) | not worse than 88.1 (the check gives one number for the target only; the gate says it lost at most 1 point) |
| `no_beat` | (see `SCOREBOARD.md`) | 86.1 (production 84.0) | not worse than production minus 1 point (same reason) |

Gate: no other signal got worse, on the open tracks and on the check tracks.

Modes that would see the change: those that read `kick` and `kick_present` (Avalanche_bands, Band_vu, Ripple_kick,
Beat_blast_kick: fewer punches on bass notes, no punches in kick-free intros), and those that read `no_beat` through
`Cast_mode_base` (Tableaux, Negative_space, Mosaic, Flip_flop, Construction, Bar_clock). The modes stay as they are.

## What I ask you
Shall the decay test go into the kick finder of the main analyzer (`music/BandKickSignals.py`)?

## What this result does not tell you
- Nobody has seen it drive a light yet: a mode that punched on every bass note will punch less, which may feel calmer.
- The kick is still decided on the arrival side, 150 ms later than today; the 5 s look-ahead absorbs it, so the lights
  are not later. On a live input without look-ahead this would add 150 ms (out of scope today).
- Weak songs stay weak: Piece of My Heart (live, 62: it misses half the kicks, a different fault), Come Together (66)
  and Genesis (65; the truth itself is less sure on the electronic songs).
- Known limit, shown on a made-up song: when one held bass note replaces another at once, the old note leaving the
  analysis window looks like a decay, so 3 of 7 such notes still count as kicks (production: 7 of 7).
- On the check tracks I know only the `kick` number; `kick_present` and `no_beat` are only known not to have lost more
  than 1 point there.
- Cost on the Raspberry Pi not measured. On the PC the whole listener step measured 0.83 ms against 1.41 ms, which is
  timing noise: the change adds a few comparisons per tick and a ring of 8 numbers.
- The kick finder reads the band levels and the kick stream already computed; no new analysis is added.
