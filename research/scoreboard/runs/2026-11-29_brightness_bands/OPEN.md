# Open tracks: `BandBrightnessAudioAnalyzer` against production (run `2026-11-29_brightness_bands`, grade 1)

10 open tracks, production `Listener`, 5 s look-ahead. Scores from 0 to 100. You may tune on these tracks and grade again as often as you need.

## Target

| Signal | Production today | Candidate | Change | Truth |
|---|---|---|---|---|
| brightness | 23.3 | 90.6 | +67.3 | 10 of 10 tracks graded, 10 of them on checked truth |

`brightness`, track by track (open tracks only):

| Track | Production today | Candidate |
|---|---|---|
| 01 Sweet Child O' Mine | 21.7 | 88.6 |
| 03 Come Together - Remastered | 17.2 | 88.9 |
| 05 Message In A Bottle - Remast | 0.5 | 87.9 |
| 07 Piece of My Heart - Live at  | 19.3 | 93.6 |
| 09 You Know I'm No Good | 23.8 | 91.2 |
| 11 Sucker for Pain (with Wiz Kh | 33.6 | 92.5 |
| 13 Another One Bites The Dust - | 13.8 | 92.7 |
| 15 Roadgame | 49.9 | 88.1 |
| 17 Genesis | 41.5 | 92.6 |
| 19 01-Plastic-People | 11.6 | 90.1 |

A dash means the truth has nothing to grade on that track (for a stretch signal: no such stretch in the song). A wrong answer there costs nothing in the score: measure it yourself and say it in the proposal.

## Gate on the other signals: PASSED

No signal production already has may lose more than 1 point on average.

| Signal | Production today | Candidate | Verdict | Tracks losing more than 5 points |
|---|---|---|---|---|
| beat | 76.4 | 76.4 | kept | none |
| bpm | 71.3 | 71.3 | kept | none |
| no_beat | 84.0 | 84.0 | kept | none |
| kick | 75.2 | 75.2 | kept | none |
| kick_present | 81.0 | 81.0 | kept | none |
| drop | 0.0 | 0.0 | kept | none |
| section_change | 0.0 | 0.0 | kept | none |
| silence | 97.7 | 97.7 | kept | none |
| loudness | 63.3 | 63.3 | kept | none |
| band_bass | 81.9 | 81.9 | kept | none |
| band_mid | 89.0 | 89.0 | kept | none |
| band_high | 92.6 | 92.6 | kept | none |

## Cost

Whole listener step on this PC: production 1.419 ms, candidate 1.357 ms (-4%). Not measured on the Raspberry Pi.
