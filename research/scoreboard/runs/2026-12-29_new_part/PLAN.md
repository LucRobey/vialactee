# Plan of run `2026-12-29_new_part`

Target: `section_change`. New line of the work list: M54.

## Before the run: the reference
The owner heard 36 moments of three open songs (2026-12-29): 20 are new parts, 13 are not, 3 not sure. The outside tool is right on 15 of the 22 it proposed that got a yes or a no, the analyzer on 7 of 14; five new parts were found by the analyzer only. These answers are now the reference of songs 05, 13 and 17. In the other songs the reference is still the tool, except that the last 10 s of a song no longer count: there the tool marks the song ending (19 of 20 songs).

## What will change
`research/experiments/models/NewPartAudioAnalyzer.py` (formula at its head): the sound of the last 1.6 s, in eleven levels already computed, is compared with the 7 s before. It announces a new part when the difference is 2.1 times what is usual in this song, at most every 10 s. It only looks backwards.

## What result is expected (written before the check)
Open songs: 27 today, about 42 with this (`explore.py`, `explore2.py`, `around.py`; 44 when the settings are chosen without the song being judged, for this family of rules; 30 when the family is chosen too). Check songs: about 35 to 40.

## How I will know it failed
Check songs not at least 5 points above today, or the gate fails.

## What it could break
Nothing else is written: only the slot `section_change`. Known weak point: the tool of the reference also compares levels before and after, so agreeing with it is partly agreeing with a method like its own. The owner's ear on the new marks is what would settle it.
