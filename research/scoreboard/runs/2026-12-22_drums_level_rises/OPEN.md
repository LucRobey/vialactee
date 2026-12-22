# Open tracks: `DrumsLevelAudioAnalyzer` against production (run `2026-12-22_drums_level_rises`, grade 1)

10 open tracks, production `Listener`, 5 s look-ahead. Scores from 0 to 100. You may tune on these tracks and grade again as often as you need.

## Target

| Signal | Production today | Candidate | Change | Truth |
|---|---|---|---|---|
| drums_level | - | 74.6 | - | 10 of 10 tracks graded, 10 of them on checked truth |
| drums_present | - | 77.2 | - | 9 of 10 tracks graded, 0 of them on checked truth |

`drums_level`, track by track (open tracks only):

| Track | Production today | Candidate |
|---|---|---|
| 01 Sweet Child O' Mine | - | 85.5 |
| 03 Come Together - Remastered | - | 72.4 |
| 05 Message In A Bottle - Remast | - | 80.9 |
| 07 Piece of My Heart - Live at  | - | 75.0 |
| 09 You Know I'm No Good | - | 74.4 |
| 11 Sucker for Pain (with Wiz Kh | - | 40.7 |
| 13 Another One Bites The Dust - | - | 77.8 |
| 15 Roadgame | - | 88.6 |
| 17 Genesis | - | 73.7 |
| 19 01-Plastic-People | - | 77.1 |

`drums_present`, track by track (open tracks only):

| Track | Production today | Candidate |
|---|---|---|
| 01 Sweet Child O' Mine | - | 94.7 |
| 03 Come Together - Remastered | - | 73.4 |
| 05 Message In A Bottle - Remast | - | 96.3 |
| 07 Piece of My Heart - Live at  | - | - |
| 09 You Know I'm No Good | - | 81.6 |
| 11 Sucker for Pain (with Wiz Kh | - | 56.3 |
| 13 Another One Bites The Dust - | - | 52.1 |
| 15 Roadgame | - | 56.7 |
| 17 Genesis | - | 89.1 |
| 19 01-Plastic-People | - | 94.9 |

A dash means the truth has nothing to grade on that track (for a stretch signal: no such stretch in the song). A wrong answer there costs nothing in the score: measure it yourself and say it in the proposal.

## Gate on the other signals: PASSED

No signal production already has may lose more than 1 point on average.

| Signal | Production today | Candidate | Verdict | Tracks losing more than 5 points |
|---|---|---|---|---|
| beat | 94.5 | 94.5 | kept | none |
| bpm | 77.4 | 77.4 | kept | none |
| no_beat | 93.3 | 93.3 | kept | none |
| bar_position | 74.8 | 74.8 | kept | none |
| beat_strength | 78.5 | 78.5 | kept | none |
| kick | 81.6 | 81.6 | kept | none |
| kick_present | 91.9 | 91.9 | kept | none |
| kick_level | 67.9 | 67.9 | kept | none |
| drop | 0.0 | 0.0 | kept | none |
| section_change | 0.0 | 0.0 | kept | none |
| silence | 97.7 | 97.7 | kept | none |
| loudness | 94.0 | 94.0 | kept | none |
| band_sub | 97.9 | 97.9 | kept | none |
| band_bass | 81.8 | 81.8 | kept | none |
| band_mid | 89.0 | 89.0 | kept | none |
| band_high | 92.6 | 92.6 | kept | none |
| brightness | 95.1 | 95.1 | kept | none |
| fullness | 93.1 | 93.1 | kept | none |

## Cost

Whole listener step on this PC: production 0.990 ms, candidate 1.022 ms (+3%). Not measured on the Raspberry Pi.
