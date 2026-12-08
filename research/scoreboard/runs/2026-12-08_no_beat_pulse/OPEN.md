# Open tracks: `AttackNoBeatAudioAnalyzer` against production (run `2026-12-08_no_beat_pulse`, grade 2)

10 open tracks, production `Listener`, 5 s look-ahead. Scores from 0 to 100. You may tune on these tracks and grade again as often as you need.

## Target

| Signal | Production today | Candidate | Change | Truth |
|---|---|---|---|---|
| no_beat | 86.1 | 93.3 | +7.2 | 8 of 10 tracks graded, 8 of them on checked truth |

Existing signals graded as if they filled the slot (the score to beat):

| Stand-in | Score | Tracks graded |
|---|---|---|
| no_beat <- not locked | 64.9 | 8 |
| no_beat <- beat trust under 0.35 | 67.4 | 8 |

`no_beat`, track by track (open tracks only):

| Track | Production today | Candidate |
|---|---|---|
| 01 Sweet Child O' Mine | 89.1 | 89.1 |
| 03 Come Together - Remastered | - | - |
| 05 Message In A Bottle - Remast | 93.7 | 96.5 |
| 07 Piece of My Heart - Live at  | 95.8 | 94.2 |
| 09 You Know I'm No Good | - | - |
| 11 Sucker for Pain (with Wiz Kh | 51.7 | 90.9 |
| 13 Another One Bites The Dust - | 94.4 | 94.4 |
| 15 Roadgame | 92.6 | 92.7 |
| 17 Genesis | 91.3 | 91.2 |
| 19 01-Plastic-People | 80.5 | 97.3 |

A dash means the truth has nothing to grade on that track (for a stretch signal: no such stretch in the song). A wrong answer there costs nothing in the score: measure it yourself and say it in the proposal.

## Gate on the other signals: PASSED

No signal production already has may lose more than 1 point on average.

| Signal | Production today | Candidate | Verdict | Tracks losing more than 5 points |
|---|---|---|---|---|
| beat | 90.3 | 90.3 | kept | none |
| bpm | 77.4 | 77.4 | kept | none |
| bar_position | 65.3 | 65.3 | kept | none |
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

Whole listener step on this PC: production 1.045 ms, candidate 1.082 ms (+4%). Not measured on the Raspberry Pi.
