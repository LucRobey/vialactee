# Open tracks: `KickLevelAudioAnalyzer` against production (run `2026-12-02_kick_level_envelope`, grade 2)

10 open tracks, production `Listener`, 5 s look-ahead. Scores from 0 to 100. You may tune on these tracks and grade again as often as you need.

## Target

| Signal | Production today | Candidate | Change | Truth |
|---|---|---|---|---|
| kick_level | - | 67.9 | - | 10 of 10 tracks graded, 9 of them on checked truth |

Existing signals graded as if they filled the slot (the score to beat):

| Stand-in | Score | Tracks graded |
|---|---|---|
| kick_level <- lowest band | 59.7 | 10 |

`kick_level`, track by track (open tracks only):

| Track | Production today | Candidate |
|---|---|---|
| 01 Sweet Child O' Mine | - | 79.4 |
| 03 Come Together - Remastered | - | 56.1 |
| 05 Message In A Bottle - Remast | - | 80.1 |
| 07 Piece of My Heart - Live at  | - | 53.5 |
| 09 You Know I'm No Good | - | 65.5 |
| 11 Sucker for Pain (with Wiz Kh | - | 68.5 |
| 13 Another One Bites The Dust - | - | 74.2 |
| 15 Roadgame | - | 78.4 |
| 17 Genesis | - | 53.6 |
| 19 01-Plastic-People | - | 69.8 |

A dash means the truth has nothing to grade on that track (for a stretch signal: no such stretch in the song). A wrong answer there costs nothing in the score: measure it yourself and say it in the proposal.

## Gate on the other signals: PASSED

No signal production already has may lose more than 1 point on average.

| Signal | Production today | Candidate | Verdict | Tracks losing more than 5 points |
|---|---|---|---|---|
| beat | 76.4 | 76.4 | kept | none |
| bpm | 71.3 | 71.3 | kept | none |
| no_beat | 86.1 | 86.1 | kept | none |
| kick | 81.5 | 81.5 | kept | none |
| kick_present | 91.9 | 91.9 | kept | none |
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

Whole listener step on this PC: production 0.970 ms, candidate 1.043 ms (+8%). Not measured on the Raspberry Pi.
