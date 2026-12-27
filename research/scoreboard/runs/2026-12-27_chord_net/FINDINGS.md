# Findings of run `2026-12-27_chord_net`: `chord` (2026-12-28)

**Its scores (80.0 and 100.0) mean nothing**: the scoreboard read only the first instant of each song. The same candidate is graded again in `2026-12-28_chord_regraded`, where the findings and the mathematics are. Here are the trials that chose it.

| On the ten open songs, in real time, where the two tools agree | right, % of the time | changes a minute |
|---|---|---|
| always the commonest chord of the song | 50.7 | 0 |
| simple matching of the 12 notes to 24 patterns (`simple.py`), best setting | 61.6 | 114 |
| one network on all bands, 64 values, songs moved by semitones | 81.1 | 55 |
| the same network for the 12 roots, 32 values each | 81.6 | 47 |
| ... **changing only when another chord leads by 0.5 (kept)** | **80.0** | **35** (BTC: 32) |
| ... 64 values each | 82.3 | 45 |
| ... 32 values, twice the learning | 81.9 | 47 |
| ... 48 values, answering 0.5 s late instead of 0.3 s | 74.5 | 40 |

Each song is graded by a network that never heard it (`learn.py`, `learn.txt`).
