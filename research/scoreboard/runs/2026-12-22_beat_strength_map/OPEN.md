# Open tracks: `MapBeatStrengthAudioAnalyzer` against production (run `2026-12-22_beat_strength_map`, grade 1)

10 open tracks, production `Listener`, 5 s look-ahead. Scores from 0 to 100. You may tune on these tracks and grade again as often as you need.

## Target

| Signal | Production today | Candidate | Change | Truth |
|---|---|---|---|---|
| beat_strength | 77.0 | 78.5 | +1.5 | 10 of 10 tracks graded, 0 of them on checked truth |

`beat_strength`, track by track (open tracks only):

| Track | Production today | Candidate |
|---|---|---|
| 01 Sweet Child O' Mine | 79.2 | 80.8 |
| 03 Come Together - Remastered | 71.4 | 72.5 |
| 05 Message In A Bottle - Remast | 94.7 | 95.0 |
| 07 Piece of My Heart - Live at  | 88.2 | 89.3 |
| 09 You Know I'm No Good | 81.5 | 83.5 |
| 11 Sucker for Pain (with Wiz Kh | 55.5 | 54.6 |
| 13 Another One Bites The Dust - | 44.4 | 44.4 |
| 15 Roadgame | 95.3 | 97.0 |
| 17 Genesis | 70.2 | 77.4 |
| 19 01-Plastic-People | 89.2 | 90.2 |

A dash means the truth has nothing to grade on that track (for a stretch signal: no such stretch in the song). A wrong answer there costs nothing in the score: measure it yourself and say it in the proposal.

## Gate on the other signals: PASSED

No signal production already has may lose more than 1 point on average.

| Signal | Production today | Candidate | Verdict | Tracks losing more than 5 points |
|---|---|---|---|---|
| beat | 94.5 | 94.5 | kept | none |
| bpm | 77.4 | 77.4 | kept | none |
| no_beat | 93.3 | 93.3 | kept | none |
| bar_position | 71.1 | 71.1 | kept | none |
| kick | 81.6 | 81.6 | kept | none |
| kick_present | 91.9 | 91.9 | kept | none |
| kick_level | 67.9 | 67.9 | kept | none |
| drop | 0.0 | 0.0 | kept | none |
| section_change | 0.0 | 0.0 | kept | none |
| silence | 97.7 | 97.7 | kept | none |
| loudness | 94.0 | 94.0 | kept | none |
| band_bass | 81.8 | 81.8 | kept | none |
| band_mid | 89.0 | 89.0 | kept | none |
| band_high | 92.6 | 92.6 | kept | none |
| brightness | 95.1 | 95.1 | kept | none |
| fullness | 93.1 | 93.1 | kept | none |

## Cost

Whole listener step on this PC: production 0.674 ms, candidate 0.871 ms (+29%). Not measured on the Raspberry Pi.
