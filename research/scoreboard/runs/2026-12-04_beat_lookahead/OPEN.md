# Open tracks: `LookaheadBeatAudioAnalyzer` against production (run `2026-12-04_beat_lookahead`, grade 3)

10 open tracks, production `Listener`, 5 s look-ahead. Scores from 0 to 100. You may tune on these tracks and grade again as often as you need.

## Target

| Signal | Production today | Candidate | Change | Truth |
|---|---|---|---|---|
| beat | 76.4 | 90.3 | +13.9 | 10 of 10 tracks graded, 10 of them on checked truth |

`beat`, track by track (open tracks only):

| Track | Production today | Candidate |
|---|---|---|
| 01 Sweet Child O' Mine | 82.3 | 98.2 |
| 03 Come Together - Remastered | 65.5 | 71.4 |
| 05 Message In A Bottle - Remast | 89.6 | 98.4 |
| 07 Piece of My Heart - Live at  | 65.3 | 90.2 |
| 09 You Know I'm No Good | 62.1 | 96.0 |
| 11 Sucker for Pain (with Wiz Kh | 64.8 | 65.6 |
| 13 Another One Bites The Dust - | 96.5 | 98.7 |
| 15 Roadgame | 96.2 | 99.1 |
| 17 Genesis | 82.3 | 91.3 |
| 19 01-Plastic-People | 59.6 | 94.3 |

A dash means the truth has nothing to grade on that track (for a stretch signal: no such stretch in the song). A wrong answer there costs nothing in the score: measure it yourself and say it in the proposal.

## Gate on the other signals: PASSED

No signal production already has may lose more than 1 point on average.

| Signal | Production today | Candidate | Verdict | Tracks losing more than 5 points |
|---|---|---|---|---|
| bpm | 77.4 | 77.4 | kept | none |
| no_beat | 86.1 | 86.1 | kept | none |
| bar_position | 49.8 | 57.7 | kept | 03, 07 |
| beat_strength | 77.0 | 77.0 | kept | none |
| kick | 81.5 | 81.5 | kept | none |
| kick_present | 91.9 | 91.9 | kept | none |
| kick_level | 67.9 | 67.9 | kept | none |
| drop | 0.0 | 0.0 | kept | none |
| section_change | 0.0 | 0.0 | kept | none |
| silence | 97.7 | 97.7 | kept | none |
| loudness | 94.0 | 94.0 | kept | none |
| band_bass | 78.5 | 78.5 | kept | none |
| band_mid | 86.4 | 86.4 | kept | none |
| band_high | 89.4 | 89.4 | kept | none |
| brightness | 95.1 | 95.1 | kept | none |
| fullness | 93.1 | 93.1 | kept | none |

## Cost

Whole listener step on this PC: production 0.897 ms, candidate 1.033 ms (+15%). Not measured on the Raspberry Pi.
