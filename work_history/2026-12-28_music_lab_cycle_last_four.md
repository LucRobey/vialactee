# 2026-12-28: music lab, the last four empty signals (M45 to M48)

> **Agent / Model:** Claude  
> **Status:** COMPLETED; `riser` and `beats_per_bar` approved by the owner on 2026-12-28  
> **Commits:** with this log

- `riser` (`2026-12-28_riser_climb`): promoted into `music/RiserSignal.py`. New truth (`research/truth/risers.py`) and grading by whole climbs: 13 of 18 on the check songs, 4 false alarms.
- `beats_per_bar` (`2026-12-28_beats_per_bar_three`): promoted into `music/BeatsPerBarSignal.py`. Says 3 on 6 of 7 songs in three, wrong 2% of the time on 26 unseen songs in four.
- `cymbal` (`2026-12-28_cymbal_net`): archived after its check, it takes hi-hats for cymbals. `tom` (`2026-12-28_tom_net`): archived before its check, good on one song only.
- Truth of toms and cymbals checked by LarsNet (`research/truth/third_opinion.py`, `run_larsnet.py`; licence for research only, nothing learned from it).
- 34 of the 36 slots are filled; no light mode reads the two new ones. `tom` and `cymbal` stay empty.
