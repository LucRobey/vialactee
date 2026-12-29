# Open tracks: `FalseVoicesAudioAnalyzer` against production (run `2026-12-29_false_voices`, grade 6)

10 open tracks, production `Listener`, 5 s look-ahead. Scores from 0 to 100. You may tune on these tracks and grade again as often as you need.

## Target

| Signal | Production today | Candidate | Change | Truth |
|---|---|---|---|---|
| vocal_present | 83.7 | 83.5 | -0.2 | 9 of 10 tracks graded, 8 of them on checked truth |
| vocal_level | 86.7 | 85.8 | -0.9 | 7 of 10 tracks graded, 7 of them on checked truth |

`vocal_present`, track by track (open tracks only):

| Track | Production today | Candidate |
|---|---|---|
| 01 Sweet Child O' Mine | 92.7 | 92.1 |
| 03 Come Together - Remastered | 94.6 | 93.7 |
| 05 Message In A Bottle - Remast | 92.7 | 93.3 |
| 07 Piece of My Heart - Live at  | 89.6 | 90.0 |
| 09 You Know I'm No Good | 95.1 | 94.6 |
| 11 Sucker for Pain (with Wiz Kh | 98.3 | 98.3 |
| 13 Another One Bites The Dust - | 90.4 | 89.9 |
| 15 Roadgame | - | - |
| 17 Genesis | 50.0 | 50.0 |
| 19 01-Plastic-People | 49.9 | 49.9 |

`vocal_level`, track by track (open tracks only):

| Track | Production today | Candidate |
|---|---|---|
| 01 Sweet Child O' Mine | 85.7 | 85.9 |
| 03 Come Together - Remastered | 88.8 | 85.8 |
| 05 Message In A Bottle - Remast | 94.0 | 93.1 |
| 07 Piece of My Heart - Live at  | 76.0 | 77.6 |
| 09 You Know I'm No Good | 93.5 | 92.3 |
| 11 Sucker for Pain (with Wiz Kh | 76.8 | 76.2 |
| 13 Another One Bites The Dust - | 92.1 | 89.9 |
| 15 Roadgame | - | - |
| 17 Genesis | - | - |
| 19 01-Plastic-People | - | - |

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
| bass_present | 84.2 | 84.2 | kept | none |
| drums_present | 95.0 | 95.0 | kept | none |
| other_present | 85.5 | 85.5 | kept | none |
| bass_level | 62.1 | 62.1 | kept | none |
| drums_level | 74.6 | 74.6 | kept | none |
| other_level | 68.0 | 68.0 | kept | none |
| layers | 66.5 | 66.3 | kept | none |
| loudness | 94.0 | 94.0 | kept | none |
| band_sub | 97.9 | 97.9 | kept | none |
| band_bass | 81.8 | 81.8 | kept | none |
| band_mid | 89.0 | 89.0 | kept | none |
| band_high | 92.6 | 92.6 | kept | none |
| brightness | 95.1 | 95.1 | kept | none |
| fullness | 93.1 | 93.1 | kept | none |
| chord | 87.0 | 87.0 | kept | none |

## Cost

Whole listener step on this PC: production 1.420 ms, candidate 1.082 ms (-24%). Not measured on the Raspberry Pi.
