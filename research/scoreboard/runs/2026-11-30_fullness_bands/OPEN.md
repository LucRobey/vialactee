# Open tracks: `BandFullnessAudioAnalyzer` against production (run `2026-11-30_fullness_bands`, grade 1)

10 open tracks, production `Listener`, 5 s look-ahead. Scores from 0 to 100. You may tune on these tracks and grade again as often as you need.

## Target

| Signal | Production today | Candidate | Change | Truth |
|---|---|---|---|---|
| fullness | - | 93.1 | - | 10 of 10 tracks graded, 10 of them on checked truth |

`fullness`, track by track (open tracks only):

| Track | Production today | Candidate |
|---|---|---|
| 01 Sweet Child O' Mine | - | 95.1 |
| 03 Come Together - Remastered | - | 94.4 |
| 05 Message In A Bottle - Remast | - | 96.0 |
| 07 Piece of My Heart - Live at  | - | 87.6 |
| 09 You Know I'm No Good | - | 93.6 |
| 11 Sucker for Pain (with Wiz Kh | - | 86.8 |
| 13 Another One Bites The Dust - | - | 95.8 |
| 15 Roadgame | - | 97.0 |
| 17 Genesis | - | 92.0 |
| 19 01-Plastic-People | - | 93.0 |

A dash means the truth has nothing to grade on that track (for a stretch signal: no such stretch in the song). A wrong answer there costs nothing in the score: measure it yourself and say it in the proposal.

## Gate on the other signals: PASSED

No signal production already has may lose more than 1 point on average.

| Signal | Production today | Candidate | Verdict | Tracks losing more than 5 points |
|---|---|---|---|---|
| beat | 76.4 | 76.4 | kept | none |
| bpm | 71.3 | 71.3 | kept | none |
| no_beat | 84.0 | 84.0 | kept | none |
| kick | 75.2 | 75.2 | kept | none |
| kick_present | 81.0 | 81.0 | kept | none |
| drop | 0.0 | 0.0 | kept | none |
| section_change | 0.0 | 0.0 | kept | none |
| silence | 97.7 | 97.7 | kept | none |
| loudness | 94.0 | 94.0 | kept | none |
| band_bass | 78.5 | 78.5 | kept | none |
| band_mid | 86.4 | 86.4 | kept | none |
| band_high | 89.4 | 89.4 | kept | none |
| brightness | 95.1 | 95.1 | kept | none |

## Cost

Whole listener step on this PC: production 0.654 ms, candidate 0.745 ms (+14%). Not measured on the Raspberry Pi.
