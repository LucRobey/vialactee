# Proposal to the owner: `bpm` (run `2026-12-04_octave_backbeat`, 2026-12-04)

## What is proposed
The analyzer often reads slow songs (around 80 BPM) at twice their tempo. When it finds a fast tempo (140 BPM or
more) and half of that tempo fits the music almost as well, the reported tempo would become the half. The beats
themselves do not change. On the ten songs nobody tuned on, the tempo would be right 90% of the time instead of 78%.
Five modes read `bpm` (`Cast_mode_base`, `Chromatic_chaser_mode`, `Extending_waves_mode`, `Impact_shockwave_mode`,
`Negative_space_mode`). They would run at half speed on songs where the rule halves the tempo.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `bpm` | 77.9 | 77.4 | 89.8 |

Gate: no other signal got worse, on the open tracks and on the check tracks.

On the tracks tuned on, production scores 71.3. Song by song there: Sucker for Pain 0 -> 86, Come Together
24 -> 60, but Piece of My Heart 68 -> 21 and Message In A Bottle 100 -> 86. Those two really are fast, and the
rule takes them for doubled slow songs part of the time.

## What I ask you
Should the tempo the analyzer reports be halved by this rule, accepting that a few really fast songs (like Piece of
My Heart) will then be read at half speed, and that on halved songs the beats keep flashing at twice the reported
tempo?

## What this result does not tell you
- On halved songs `bpm` and `beat` disagree by a factor of two (the lights flash on eighth notes while the tempo
  says quarter notes). Halving the beats as well failed the gate (finding 4 of `FINDINGS.md`).
- Nobody has seen it drive a light. The cost is about +4% of a listener step on this PC (1.07 ms against 1.03 ms),
  not measured on the Raspberry Pi.
- The truth is two beat trackers agreeing. On Sucker for Pain their beats fall on the weaker onsets of the song,
  and I could not tell why (question added to `research/OWNER_QUESTIONS.md`).
- The 89.8 on the check tracks is one number. I did not look at which songs gained or lost there.
