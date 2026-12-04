# Plan of run `2026-12-04_octave_backbeat`

Target: `bpm`. Idea from the work list: M08.

Why M08 and not M07: M07 (`beat_strength`) is the first open line, but its truth cannot grade: `scoreboard.py`
gives it only an indicative score, and the owner question that would unlock it (`research/OWNER_QUESTIONS.md`)
is still waiting. M08 is the next open line.

Looked first (offline, open tracks only, `tune_octave.py`): production is at double tempo on Come Together
(truth 84, production 166) and Sucker for Pain (84 / 168), and right on Piece of My Heart (162 / 161) and
Message In A Bottle (151 / 151). Three features measured at production's tempo do not separate the doubled songs
from the fast ones: every-other-beat weakness of the drum stream, kick-snare backbeat, and the judge's own score at
half tempo against its score at the chosen tempo. The last one separates best; the offline replay gives 76.9
(production 71.2) and costs Piece of My Heart.

## What will change
`research/experiments/models/OctaveJudgeAudioAnalyzer.py`: production's tempo follower runs unchanged; after each
sweep, if its tempo B is at least 140 BPM and the judge's match score at B/2 is above 55% of its score at B, the
candidate reports B/2 (`effective_bpm`, copied into `bpm`) and drops every other beat (keeping the stronger parity).

## What result is expected
`bpm` about 77 on the open tracks (production 71), as in the replay: Come Together and Sucker for Pain gain,
Piece of My Heart loses about half its tempo score. `beat` should move little on average (gains on the two doubled
songs, losses on Piece of My Heart).

## How I will know it failed
Under 75 on the open tracks, or the gate fails on `beat`, or the check tracks gain less than 2 points on `bpm`
(the check set holds two doubled songs too, Hotel California and Where Is My Mind, and fast ones like Bohemian
Rhapsody).

## What it could break
`beat` (every other beat dropped while halved), and through it `no_beat` and anything reading the beat count;
the gate checks all of them.
