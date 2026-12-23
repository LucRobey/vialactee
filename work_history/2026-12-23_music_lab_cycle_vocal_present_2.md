# 2026-12-23: music lab cycle, `vocal_present` again, more songs (M39)

The owner approved the download of the Jamendo corpus for singing voice detection (93 songs, CC BY 4.0, https://zenodo.org/records/2585988).

- `research/analyzer_trials/jamendo_songs.py` prepares 91 of them (two have marks that do not fit); the corpus itself is not committed.
- Candidate `research/experiments/models/VocalPresentMoreAudioAnalyzer.py` with `VocalPresentMoreNet.npz`: on the check songs, in real time, false voice 6.6%, singing missed 33.1% (6.0% and 37.2% before; bar 10% and 30%). Proposed, the owner decides.
- A larger network or a longer learning changes little.
- Commits: none (waits for the owner).

Report: `research/scoreboard/runs/2026-12-23_vocal_present_more_songs/FINDINGS.md`.
