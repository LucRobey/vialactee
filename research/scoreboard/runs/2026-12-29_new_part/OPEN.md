# Open tracks: `NewPartAudioAnalyzer` against production (run `2026-12-29_new_part`, grade 1)

10 open tracks, production `Listener`, 5 s look-ahead. Scores from 0 to 100. You may tune on these tracks and grade again as often as you need.

## Target

| Signal | Production today | Candidate | Change | Truth |
|---|---|---|---|---|
| section_change | 27.1 | 44.4 | +17.3 | 10 of 10 tracks graded, 3 of them on checked truth |

Existing signals graded as if they filled the slot (the score to beat):

| Stand-in | Score | Tracks graded |
|---|---|---|
| section_change <- the 'song change' flag | 0.0 | 10 |

`section_change`, track by track (open tracks only):

| Track | Production today | Candidate |
|---|---|---|
| 01 Sweet Child O' Mine | 22.2 | 46.7 |
| 03 Come Together - Remastered | 14.3 | 40.0 |
| 05 Message In A Bottle - Remast | 36.4 | 33.3 |
| 07 Piece of My Heart - Live at  | 0.0 | 0.0 |
| 09 You Know I'm No Good | 20.0 | 40.0 |
| 11 Sucker for Pain (with Wiz Kh | 33.3 | 62.5 |
| 13 Another One Bites The Dust - | 16.7 | 66.7 |
| 15 Roadgame | 25.0 | 44.4 |
| 17 Genesis | 72.7 | 46.2 |
| 19 01-Plastic-People | 30.0 | 64.0 |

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
| breakdown | 93.1 | 93.1 | kept | none |
| riser | 66.8 | 66.8 | kept | none |
| silence | 97.7 | 97.7 | kept | none |
| bass_present | 84.2 | 84.2 | kept | none |
| drums_present | 95.0 | 95.0 | kept | none |
| vocal_present | 84.3 | 84.3 | kept | none |
| other_present | 85.5 | 85.5 | kept | none |
| bass_level | 62.1 | 62.1 | kept | none |
| drums_level | 74.6 | 74.6 | kept | none |
| vocal_level | 85.0 | 85.0 | kept | none |
| other_level | 68.0 | 68.0 | kept | none |
| layers | 66.4 | 66.4 | kept | none |
| loudness | 94.0 | 94.0 | kept | none |
| band_sub | 97.9 | 97.9 | kept | none |
| band_bass | 81.8 | 81.8 | kept | none |
| band_mid | 89.0 | 89.0 | kept | none |
| band_high | 92.6 | 92.6 | kept | none |
| brightness | 95.1 | 95.1 | kept | none |
| fullness | 93.1 | 93.1 | kept | none |
| chord | 87.0 | 87.0 | kept | none |

## Cost

Whole listener step on this PC: production 1.798 ms, candidate 1.865 ms (+4%). Not measured on the Raspberry Pi.
