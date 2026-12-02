# Open tracks: `KickDecayAudioAnalyzer` against production (run `2026-12-01_kick_false_alarms`, grade 1)

10 open tracks, production `Listener`, 5 s look-ahead. Scores from 0 to 100. You may tune on these tracks and grade again as often as you need.

## Target

| Signal | Production today | Candidate | Change | Truth |
|---|---|---|---|---|
| kick | 75.2 | 81.5 | +6.3 | 10 of 10 tracks graded, 10 of them on checked truth |

Existing signals graded as if they filled the slot (the score to beat):

| Stand-in | Score | Tracks graded |
|---|---|---|
| kick <- beat tag | 59.6 | 10 |
| kick <- sudden rise of the lowest band | 68.6 | 10 |

`kick`, track by track (open tracks only):

| Track | Production today | Candidate |
|---|---|---|
| 01 Sweet Child O' Mine | 93.1 | 93.2 |
| 03 Come Together - Remastered | 66.0 | 65.9 |
| 05 Message In A Bottle - Remast | 95.1 | 95.1 |
| 07 Piece of My Heart - Live at  | 62.9 | 61.9 |
| 09 You Know I'm No Good | 76.4 | 83.3 |
| 11 Sucker for Pain (with Wiz Kh | 78.2 | 83.1 |
| 13 Another One Bites The Dust - | 77.4 | 84.7 |
| 15 Roadgame | 60.1 | 86.7 |
| 17 Genesis | 49.3 | 65.2 |
| 19 01-Plastic-People | 93.3 | 96.0 |

A dash means the truth has nothing to grade on that track (for a stretch signal: no such stretch in the song). A wrong answer there costs nothing in the score: measure it yourself and say it in the proposal.

## Gate on the other signals: PASSED

No signal production already has may lose more than 1 point on average.

| Signal | Production today | Candidate | Verdict | Tracks losing more than 5 points |
|---|---|---|---|---|
| beat | 76.4 | 76.4 | kept | none |
| bpm | 71.3 | 71.3 | kept | none |
| no_beat | 84.0 | 86.1 | kept | none |
| kick_present | 81.0 | 88.3 | kept | none |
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

Whole listener step on this PC: production 1.408 ms, candidate 0.827 ms (-41%). Not measured on the Raspberry Pi.
