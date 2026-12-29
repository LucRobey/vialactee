# Open tracks: `FamilyEarAudioAnalyzer` against production (run `2026-12-29_family_ear`, grade 1)

10 open tracks, production `Listener`, 5 s look-ahead. Scores from 0 to 100. You may tune on these tracks and grade again as often as you need.

## Target

| Signal | Production today | Candidate | Change | Truth |
|---|---|---|---|---|
| vocal_level | 86.4 | 86.7 | +0.3 | 7 of 10 tracks graded, 7 of them on checked truth |
| bass_present | 80.8 | 84.2 | +3.5 | 10 of 10 tracks graded, 10 of them on checked truth |
| layers | 67.2 | 66.5 | -0.8 | 10 of 10 tracks graded, 8 of them on checked truth |

`vocal_level`, track by track (open tracks only):

| Track | Production today | Candidate |
|---|---|---|
| 01 Sweet Child O' Mine | 89.6 | 85.7 |
| 03 Come Together - Remastered | 85.7 | 88.8 |
| 05 Message In A Bottle - Remast | 89.6 | 94.0 |
| 07 Piece of My Heart - Live at  | 77.3 | 76.0 |
| 09 You Know I'm No Good | 93.8 | 93.5 |
| 11 Sucker for Pain (with Wiz Kh | 78.4 | 76.8 |
| 13 Another One Bites The Dust - | 90.2 | 92.1 |
| 15 Roadgame | - | - |
| 17 Genesis | - | - |
| 19 01-Plastic-People | - | - |

`bass_present`, track by track (open tracks only):

| Track | Production today | Candidate |
|---|---|---|
| 01 Sweet Child O' Mine | 71.6 | 71.5 |
| 03 Come Together - Remastered | 97.1 | 94.9 |
| 05 Message In A Bottle - Remast | 98.3 | 96.5 |
| 07 Piece of My Heart - Live at  | 36.0 | 74.9 |
| 09 You Know I'm No Good | 86.9 | 84.3 |
| 11 Sucker for Pain (with Wiz Kh | 94.1 | 97.8 |
| 13 Another One Bites The Dust - | 79.7 | 79.6 |
| 15 Roadgame | 99.4 | 99.7 |
| 17 Genesis | 72.1 | 72.1 |
| 19 01-Plastic-People | 72.7 | 71.1 |

`layers`, track by track (open tracks only):

| Track | Production today | Candidate |
|---|---|---|
| 01 Sweet Child O' Mine | 57.2 | 78.1 |
| 03 Come Together - Remastered | 67.2 | 67.4 |
| 05 Message In A Bottle - Remast | 90.7 | 91.0 |
| 07 Piece of My Heart - Live at  | 41.7 | 12.0 |
| 09 You Know I'm No Good | 82.6 | 82.9 |
| 11 Sucker for Pain (with Wiz Kh | 58.2 | 58.8 |
| 13 Another One Bites The Dust - | 51.5 | 51.7 |
| 15 Roadgame | 98.0 | 98.4 |
| 17 Genesis | 37.9 | 37.1 |
| 19 01-Plastic-People | 87.0 | 87.1 |

A dash means the truth has nothing to grade on that track (for a stretch signal: no such stretch in the song). A wrong answer there costs nothing in the score: measure it yourself and say it in the proposal.

## Gate on the other signals: PASSED

No signal production already has may lose more than 1 point on average.

| Signal | Production today | Candidate | Verdict | Tracks losing more than 5 points |
|---|---|---|---|---|
| beat | 94.7 | 94.7 | kept | none |
| bpm | 80.3 | 80.3 | kept | none |
| no_beat | 93.3 | 93.3 | kept | none |
| bar_position | 76.6 | 76.6 | kept | none |
| beats_per_bar | 100.0 | 100.0 | kept | none |
| beat_strength | 78.5 | 78.5 | kept | none |
| kick | 81.6 | 81.6 | kept | none |
| snare | 86.3 | 86.3 | kept | none |
| hat | 78.7 | 78.7 | kept | none |
| kick_present | 91.9 | 91.9 | kept | none |
| kick_level | 67.9 | 67.9 | kept | none |
| drop | 0.0 | 0.0 | kept | none |
| section_change | 20.0 | 20.0 | kept | none |
| breakdown | 93.1 | 93.1 | kept | none |
| riser | 66.8 | 66.8 | kept | none |
| silence | 97.7 | 97.7 | kept | none |
| drums_present | 95.0 | 95.0 | kept | none |
| vocal_present | 83.7 | 83.7 | kept | none |
| other_present | 85.5 | 85.5 | kept | none |
| bass_level | 62.1 | 62.1 | kept | none |
| drums_level | 74.6 | 74.6 | kept | none |
| other_level | 68.0 | 68.0 | kept | none |
| loudness | 94.0 | 94.0 | kept | none |
| band_sub | 97.9 | 97.9 | kept | none |
| band_bass | 81.8 | 81.8 | kept | none |
| band_mid | 89.0 | 89.0 | kept | none |
| band_high | 92.6 | 92.6 | kept | none |
| brightness | 95.1 | 95.1 | kept | none |
| fullness | 93.1 | 93.1 | kept | none |
| chord | 87.0 | 87.0 | kept | none |

## Cost

Whole listener step on this PC: production 1.656 ms, candidate 1.641 ms (-1%). Not measured on the Raspberry Pi.
