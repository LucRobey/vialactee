# 2026-12-28: music lab, `chord` (M43)

> **Agent / Model:** Claude  
> **Status:** COMPLETED, approved by the owner on 2026-12-28  
> **Commits:** with this log

- `2026-12-27_chord_net` (trials; its scores are void) and `2026-12-28_chord_regraded` (87.0 open, 87.9 check): one small network for the 12 roots, on 80 semitone bands.
- The scoreboard read only the first instant of each song when grading `chord`: fixed, `research/tests/test_chord_grading.py`.
- Truth: `chords.second`, a second opinion made by `research/analyzer_trials/chords_by_notes.py`. Nothing else changed in the truth files.
- Promoted into `music/ChordSignal.py`, reading the new `semitone_bands` of `music/AudioIngestion.py`: identical to the graded version at all 339,022 moments of the 20 songs, and no other signal moved. No light mode reads it.
- `research/analyzer_trials/chord_songs.py`: 150 songs with the chords of BTC, to learn from.
