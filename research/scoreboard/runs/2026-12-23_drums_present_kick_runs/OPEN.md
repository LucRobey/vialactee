# Open tracks: `DrumsPresentAudioAnalyzer` against production (run `2026-12-23_drums_present_kick_runs`, grade 2)

10 open tracks, production `Listener`, 5 s look-ahead. Scores from 0 to 100. You may tune on these tracks and grade again as often as you need.

## Target

| Signal | Production today | Candidate | Change | Truth |
|---|---|---|---|---|
| drums_present | - | 95.0 | - | 10 of 10 tracks graded, 9 of them on checked truth |

`drums_present`, track by track (open tracks only):

| Track | Production today | Candidate |
|---|---|---|
| 01 Sweet Child O' Mine | - | 100.0 |
| 03 Come Together - Remastered | - | 92.5 |
| 05 Message In A Bottle - Remast | - | 99.1 |
| 07 Piece of My Heart - Live at  | - | 89.2 |
| 09 You Know I'm No Good | - | 85.8 |
| 11 Sucker for Pain (with Wiz Kh | - | 93.5 |
| 13 Another One Bites The Dust - | - | 97.9 |
| 15 Roadgame | - | 99.5 |
| 17 Genesis | - | 93.3 |
| 19 01-Plastic-People | - | 99.0 |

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
| breakdown | 93.1 | 93.1 | kept | none |
| silence | 97.7 | 97.7 | kept | none |
| vocal_present | 83.7 | 83.7 | kept | none |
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

## Cost

Whole listener step on this PC: production 0.995 ms, candidate 1.666 ms (+67%). Not measured on the Raspberry Pi.
