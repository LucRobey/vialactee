# Plan of run `2026-12-23_vocal_present_held_notes`

Target: `vocal_present`. Idea from the work list: M39.

## What will change
Same two networks as production, same sizes, learned again with extra examples mixed into the learning songs: held, dark voices ("ooh"), made from sung vowels of the open songs and by calculation, labelled voice; and flute, organ and synth notes held on the same pitches, labelled no voice. A candidate file reads the new weights. No download.

## What result is expected
On songs a network never heard (5 folds over the 150 learning songs): false voices not above today's (3.4% outside the truth, 3.5% on the open songs), held and dark voices heard more than today (41% of 9 s). On Where Is My Mind, never learned from, more than 6% heard after 160 s.

## How I will know it failed
- False voices on never-heard songs rise by more than 0.3 points in either group: dropped, whatever is gained (the owner: a voice where there is none is the worst mistake).
- Or Where Is My Mind after 160 s stays under 30% heard: the examples do not teach the real thing.
- Then the check songs, once: false voices above 4.7%, or missed above 32.8% (production): dropped.

## What it could break
Only `vocal_present`; the gate checks the others.

Said beforehand: Where Is My Mind (04) is a check song that I have studied closely, and I use it here to steer. It is no longer blind, so the check is also reported on the nine others.
