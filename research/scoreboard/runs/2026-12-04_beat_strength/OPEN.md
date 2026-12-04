# Open tracks: `BeatStrengthAudioAnalyzer` against production (run `2026-12-04_beat_strength`, grade 1)

10 open tracks, production `Listener`, 5 s look-ahead. Scores from 0 to 100. You may tune on these tracks and grade again as often as you need.

## Target

| Signal | Production today | Candidate | Change | Truth |
|---|---|---|---|---|
| beat_strength | - | 77.0 | - | 10 of 10 tracks graded, 0 of them on checked truth |

`beat_strength`, track by track (open tracks only):

| Track | Production today | Candidate |
|---|---|---|
| 01 Sweet Child O' Mine | - | 79.2 |
| 03 Come Together - Remastered | - | 71.4 |
| 05 Message In A Bottle - Remast | - | 94.7 |
| 07 Piece of My Heart - Live at  | - | 88.2 |
| 09 You Know I'm No Good | - | 81.5 |
| 11 Sucker for Pain (with Wiz Kh | - | 55.5 |
| 13 Another One Bites The Dust - | - | 44.4 |
| 15 Roadgame | - | 95.3 |
| 17 Genesis | - | 70.2 |
| 19 01-Plastic-People | - | 89.2 |

A dash means the truth has nothing to grade on that track (for a stretch signal: no such stretch in the song). A wrong answer there costs nothing in the score: measure it yourself and say it in the proposal.

## Gate on the other signals: PASSED

No signal production already has may lose more than 1 point on average.

| Signal | Production today | Candidate | Verdict | Tracks losing more than 5 points |
|---|---|---|---|---|
| beat | 76.4 | 76.4 | kept | none |
| bpm | 77.4 | 77.4 | kept | none |
| no_beat | 86.1 | 86.1 | kept | none |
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

Whole listener step on this PC: production 0.908 ms, candidate 0.871 ms (-4%). Not measured on the Raspberry Pi.
