# 2026-12-23: the owner's ear on eight songs

> **Agent / Model:** Claude  
> **Status:** COMPLETED  
> **Commits:** see git log

- The owner checked in the review tool the voice lane of Where Is My Mind (04) and the drums lane of Piece of My Heart (07), and said for 07 and 13 "the drums present is equivalent to kick present". The drums lane of 13 was written by the assistant on that word, as a copy of its kick lane.
- `build_truth` run on 02, 03, 04, 07, 11, 13, 14, 16: only the lanes named here changed.
- `research/scoreboard/scoreboard.py`: a `vocal_present` lane checked by ear is graded on the whole song, not only where the two tools agree. One test added.
- Voice, song 04: the owner changed 6 s of 105, so the truth was right and the detector is wrong. In real time: false voice 4.5%, 65% missed; first version 4.7% and 74%. From 165 s on, 5% of the singing heard, about half before.
- Drums: the kick and drums lanes contradict each other for 234 s of Hotel California, 135 s of Sucker for Pain, 97 s of Nightcall, 83 s of Flashback, 21 s of Come Together. Asked whether the kick lane is right for the drums in these five songs, the owner answered "yes for all"; their drums lanes were written by the assistant as copies of the kick lanes.
- Research tests: 262 pass.
