# Proposal to the owner: `no_beat` (run `2026-12-08_no_beat_pulse`, 2026-12-08)

## What is proposed
Today `no_beat` says "no beat" only when no kick has come for 2 s *and* the tempo follower is unsure. Some drumless
passages have a steady piano, pad or bass, so the follower stays sure and the lights keep flashing invented beats.
This adds a second reason next to "the follower is unsure": the low end holds notes instead of being hit (its
rise is under 8% of its level). On the songs I tuned on, it finds Sucker for Pain's intro and Plastic People's breaks.
On the songs nobody looked at, it gains on one song, loses on one, and changes nothing on average. Nothing else in the analyzer changes.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `no_beat` | 88.2 | 93.3 | 88.3 |

Production on the tracks tuned on: 86.1. Gate: no other signal got worse, on the open tracks and on the check tracks.

Song by song (all in `TRACKS.md`): Sucker for Pain 52 -> 91, Plastic People 81 -> 97, Message In A Bottle 94 -> 97,
Nobody Rules the Streets 82 -> 90 (check), Bohemian Rhapsody 74 -> 67 (check), Piece of My Heart 96 -> 94; the other
eight graded songs within 1 point.

## What I ask you
The check songs do not confirm the gain (88.2 -> 88.3), but they do not refuse it either. Under your rule "if the
results are better, use the better one" it qualifies by 0.1 point. Do you want it promoted into `music/BandKickSignals.py`,
knowing it also says "no beat" more often on songs with soft drums (Come Together 1% -> 9% of the song)?

## What this result does not tell you
- The gain rests on few passages: two open songs and one check song. Six check songs, with few drumless passages that keep a steady pulse, show nothing either way.
- Songs without a no-beat stretch are not graded. Measured by hand on the open songs: "no beat" by mistake on Come
  Together goes from 0.7% to 9.0% of the song, on You Know I'm No Good it stays at 5.1%. Inside the beat parts of the graded
  songs it rises on Sucker for Pain (10% -> 17%) and Piece of My Heart (8.5% -> 11.5%).
- Bohemian Rhapsody loses 6.4 points and I have not looked why (it is a check song).
- Sucker for Pain's gain is fragile: its intro reads 0.074, just under the 0.08 threshold, and a threshold of 0.07 would lose most of it.
- Cost: +4% on the whole listener step on this PC (1.045 ms -> 1.082 ms; the first grade read +9%, so this is noisy).
  Not measured on the Raspberry Pi.
- Modes that read `no_beat` will see it on more often in drumless passages. Nobody has watched it drive a light yet.
- At promotion, the rise of the three lowest bands should come from the analyzer's own `dE` (the candidate recomputes it
  from the band levels; same numbers).
