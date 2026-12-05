# Open tracks: `BarCount8AudioAnalyzer` against production (run `2026-12-04_bar_on_planned_beats`, grade 1)

10 open tracks, production `Listener`, 5 s look-ahead. Scores from 0 to 100. You may tune on these tracks and grade again as often as you need.

## Target

| Signal | Production today | Candidate | Change | Truth |
|---|---|---|---|---|
| bar_position | 57.7 | 65.3 | +7.6 | 10 of 10 tracks graded, 10 of them on checked truth |

`bar_position`, track by track (open tracks only):

| Track | Production today | Candidate |
|---|---|---|
| 01 Sweet Child O' Mine | 87.3 | 87.2 |
| 03 Come Together - Remastered | 38.8 | 48.7 |
| 05 Message In A Bottle - Remast | 47.6 | 41.6 |
| 07 Piece of My Heart - Live at  | 8.1 | 19.1 |
| 09 You Know I'm No Good | 70.5 | 70.5 |
| 11 Sucker for Pain (with Wiz Kh | 25.9 | 87.1 |
| 13 Another One Bites The Dust - | 100.0 | 100.0 |
| 15 Roadgame | 66.0 | 66.0 |
| 17 Genesis | 41.3 | 41.3 |
| 19 01-Plastic-People | 91.2 | 91.2 |

A dash means the truth has nothing to grade on that track (for a stretch signal: no such stretch in the song). A wrong answer there costs nothing in the score: measure it yourself and say it in the proposal.

## Gate on the other signals: PASSED

No signal production already has may lose more than 1 point on average.

| Signal | Production today | Candidate | Verdict | Tracks losing more than 5 points |
|---|---|---|---|---|
| beat | 90.3 | 90.3 | kept | none |
| bpm | 77.4 | 77.4 | kept | none |
| no_beat | 86.1 | 86.1 | kept | none |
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

Whole listener step on this PC: production 0.696 ms, candidate 0.470 ms (-32%). Not measured on the Raspberry Pi.
