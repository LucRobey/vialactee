# Findings of run `2026-12-29_new_part`: `section_change` (2026-12-29)

For the owner, who wants to follow the reasoning and the mathematics.

## What I found
1. **The reference is right about two times in three.** The owner judged 36 moments of three open songs. Of the 22 moments of the outside tool that got a yes or a no, 15 are new parts; of the analyzer's 14, 7 are. Five of the 20 real new parts were found by the analyzer only. The tool's own strength does not tell its right moments from its wrong ones (a "no" has 7.9, a "yes" has 2.8).
2. **The tool marks the end of the song.** In 19 of the 20 songs its last new part is in the last 10 s. Those marks no longer count.
3. **Comparing "now" with "just before" finds twice as many new parts on the songs it was tuned on**: 38 of 74 instead of 17, and 45% of its marks are right instead of 37%. Score 27.1 to 44.4.
4. **On the ten check songs the gain is smaller**: 32 of 84 instead of 24, 42% right instead of 40%, score 31.3 to 39.1. Five songs get better (Sugar and Stayin' Alive by 50 points) and five get worse (Bohemian Rhapsody by 28).
5. **Without the 5 s look-ahead the gain on the check songs is only 3.9 points** (31.3 to 35.2; open songs 42.6). The rule itself never looks ahead, but the levels it reads are less exact without it (`live.py`).
6. **The owner's answers favour it, on few moments.** Of its marks that fall within 2 s of a moment with a yes or a no, 10 of 12 are right; today's rule, 7 of 14. Eleven more of its marks on those songs were never heard.

7. **Second listening, blind (2026-12-30): the new rule hears the right changes, late.** 20 of its 21 marks are new parts for the owner, 15 of 20 for today's rule. The owner moved most lines to the exact start: the new rule's marks come 1.5 s after it (middle value), today's 0.0 s. So within 2 s both find 11 of the 25 parts, within 3 s 16 against 13, within 5 s 20 against 15 (`second_ear.py` gives the scores of the 20 songs at each tolerance). The lateness is built in: the rule waits until enough of its last 1.6 s belong to the new part.

## The mathematics
Eleven levels, each between 0 and 1, are already computed: drums, bass, voice, other instruments, loudness, sub, bass band, middle, treble, brightness, fullness. They are averaged over blocks of 0.1 s; `x(t)` is that list of eleven numbers.

How far is the sound of now from the sound of just before?

    now(t)    = mean of x over the last 1.6 s
    before(t) = mean of x over the 7 s before those (at least 4 s are needed)
    d(t)      = square root of the sum, over the eleven levels, of (now - before)^2

How much does this song usually move? A running mean of `d` over about 30 s, never under 0.05 so that a still song does not make everything look big:

    u(t) = u(t - 0.1 s) + (0.1 / 30) * (d(t) - u(t - 0.1 s))          (a plain mean during the first 30 s)

A new part is announced when

    d(t) / u(t) > 2.1

and the last one is at least 10 s old, and `d / u` has come back under 1.05 since then (one change must not be announced twice).

The reference works in a similar way but with hindsight: it compares the 8 bars before a bar line with the 8 bars after, on levels measured on separated instruments, and keeps the biggest differences of the whole song. So agreeing with it is partly agreeing with a method like its own.

## One moment, worked through
Another One Bites The Dust, mark at 102.1 s (the owner: yes, at 101.2 s). `moment.py`:

| level | before | now | gap squared |
|---|---|---|---|
| fullness | 0.86 | 0.27 | 0.354 |
| voice | 0.52 | 0.02 | 0.252 |
| middle | 0.81 | 0.45 | 0.128 |
| loudness | 0.67 | 0.42 | 0.065 |
| the seven others | | | 0.118 |

Sum 0.92, square root `d` = 0.96. Usual distance `u` = 0.44. 0.96 / 0.44 = 2.17, over 2.1: a new part.

## What was tried
Offline replays on the open songs (`explore.py`, `explore2.py`, `around.py`); "song left out" means the settings were chosen on nine songs and scored on the tenth.

| Rule | Best score | Song left out | Kept? |
|---|---|---|---|
| today | 27.1 | | |
| a mark every 8 s, knowing nothing | 19.7 | | |
| four families only | 42.1 | 35.5 | no |
| four bands only | 42.2 | 27.4 | no |
| loudness, bands, brightness, fullness | 41.0 | 22.5 | no |
| **all eleven levels** | 44.7 | 44.1 | yes |
| not divided by the usual distance | 42.2 | 27.6 | no |
| divided by the usual distance | 44.7 | 36.4 | yes |

Choosing the family of rules as well, song left out, gives 30: the search was wide for ten songs, so a fall on the check songs was expected. Around the final settings the score stays between 38 and 44 (limit 1.8 to 2.2, now 1.2 to 2 s, before 4 to 10 s, pause 6 to 14 s). Taking out any one level changes it by about 2 points at most. Graded once: 44.4. Cost: 0.011 ms for one block, one tick in six, on this PC.

## What is still open
- Being less late. A shorter `now` answers sooner but takes more drum fills for new parts; not tested with the owner's exact times.
- Songs that change all the time (Bohemian Rhapsody): the usual distance grows and hides the changes. This is a guess, not tested.
- A new part that keeps the same instruments at the same level (new chords, new melody) cannot be heard by this rule. Next idea: add how different the notes are to `d`.
