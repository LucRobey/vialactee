# Open tracks: `KickPresentHold2AudioAnalyzer` against production (run `2026-12-01_kick_present_hold_new_kicks`, grade 1)

10 open tracks, production `Listener`, 5 s look-ahead. Scores from 0 to 100. You may tune on these tracks and grade again as often as you need.

## Target

| Signal | Production today | Candidate | Change | Truth |
|---|---|---|---|---|
| kick_present | 91.9 | 94.3 | +2.4 | 10 of 10 tracks graded, 9 of them on checked truth |

`kick_present`, track by track (open tracks only):

| Track | Production today | Candidate |
|---|---|---|
| 01 Sweet Child O' Mine | 81.8 | 87.1 |
| 03 Come Together - Remastered | 87.8 | 93.7 |
| 05 Message In A Bottle - Remast | 99.9 | 99.9 |
| 07 Piece of My Heart - Live at  | 86.8 | 82.3 |
| 09 You Know I'm No Good | 93.0 | 98.0 |
| 11 Sucker for Pain (with Wiz Kh | 81.1 | 96.1 |
| 13 Another One Bites The Dust - | 98.5 | 99.3 |
| 15 Roadgame | 98.4 | 96.4 |
| 17 Genesis | 93.1 | 91.8 |
| 19 01-Plastic-People | 99.0 | 98.5 |

A dash means the truth has nothing to grade on that track (for a stretch signal: no such stretch in the song). A wrong answer there costs nothing in the score: measure it yourself and say it in the proposal.

## Gate on the other signals: PASSED

No signal production already has may lose more than 1 point on average.

| Signal | Production today | Candidate | Verdict | Tracks losing more than 5 points |
|---|---|---|---|---|
| beat | 76.4 | 76.4 | kept | none |
| bpm | 71.3 | 71.3 | kept | none |
| no_beat | 86.1 | 86.1 | kept | none |
| kick | 81.5 | 81.5 | kept | none |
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

Whole listener step on this PC: production 0.541 ms, candidate 0.663 ms (+22%). Not measured on the Raspberry Pi.
