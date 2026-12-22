# 2026-12-23: music lab cycle, `vocal_present` (M39)

Asked by the owner: knowing whether someone sings matters more than the level, and the worst mistake is a voice reported where there is none.

- Grading (outside the lab run): `vocal_present` counts only where Demucs and Open-Unmix give the same answer (`measures.presence_agreement`, `scoreboard.AGREED_PRESENCE`).
- `research/analyzer_trials/voice_songs.py` separates 49 more songs to learn from; its output is not committed. `voice_truth.py` prints the agreement per song.
- Candidate `research/experiments/models/VocalPresentAudioAnalyzer.py` with `VocalPresentNet.npz`: on the check songs, in real time, wrongly on 6.0%, singing missed 37%. The plan's bar was 30% missed: kept in the lab.
- Commits: none (waits for the owner).

Report: `research/scoreboard/runs/2026-12-22_vocal_present_net/FINDINGS.md`.
