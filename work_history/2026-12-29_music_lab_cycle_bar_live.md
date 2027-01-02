# 2026-12-29: music lab, `bar_position` with live sound (M49)

> **Agent / Model:** Claude  
> **Status:** COMPLETED; approved by the owner on 2026-12-29  
> **Commits:** with this log

- Found: with no look-ahead `bar_position` stayed on 1 for whole songs (25% right, chance). A beat was measured from the two beats after it, which live sound has not played yet, so it was never measured.
- `music/BarPositionSignal.py`: beats wait until they can be measured. Live sound: 74.1 on the open songs, 78.2 on the check songs. With the 5 s look-ahead nothing changes.
- Proof: the 20 songs replayed before and after (339,022 moments each way). With the look-ahead no signal moves; without it only `bar_position` does.
- Tried and left out: a network that hears the first beat of a bar (helps three songs, ruins two).
- `research/analyzer_trials/family_songs.py`: 93 more songs separated into four families, for the next runs.
