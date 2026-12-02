# Open tracks: `KickPresentStrictAudioAnalyzer` against production (run `2026-12-01_kick_present_strict`, grade 1)

10 open tracks, production `Listener`, 5 s look-ahead. Scores from 0 to 100. You may tune on these tracks and grade again as often as you need.

## Target

| Signal | Production today | Candidate | Change | Truth |
|---|---|---|---|---|
| kick_present | 81.0 | 86.9 | +5.9 | 10 of 10 tracks graded, 9 of them on checked truth |

`kick_present`, track by track (open tracks only):

| Track | Production today | Candidate |
|---|---|---|
| 01 Sweet Child O' Mine | 80.8 | 90.3 |
| 03 Come Together - Remastered | 83.5 | 83.6 |
| 05 Message In A Bottle - Remast | 63.7 | 69.9 |
| 07 Piece of My Heart - Live at  | 72.5 | 68.3 |
| 09 You Know I'm No Good | 92.7 | 96.8 |
| 11 Sucker for Pain (with Wiz Kh | 75.7 | 90.4 |
| 13 Another One Bites The Dust - | 96.5 | 98.6 |
| 15 Roadgame | 78.2 | 80.8 |
| 17 Genesis | 80.3 | 92.7 |
| 19 01-Plastic-People | 86.0 | 97.6 |

A dash means the truth has nothing to grade on that track (for a stretch signal: no such stretch in the song). A wrong answer there costs nothing in the score: measure it yourself and say it in the proposal.

## Gate on the other signals: PASSED

No signal production already has may lose more than 1 point on average.

| Signal | Production today | Candidate | Verdict | Tracks losing more than 5 points |
|---|---|---|---|---|
| beat | 76.4 | 76.4 | kept | none |
| bpm | 71.3 | 71.3 | kept | none |
| no_beat | 84.0 | 84.0 | kept | none |
| kick | 75.2 | 75.2 | kept | none |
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

Whole listener step on this PC: production 1.408 ms, candidate 1.543 ms (+10%). Not measured on the Raspberry Pi.
