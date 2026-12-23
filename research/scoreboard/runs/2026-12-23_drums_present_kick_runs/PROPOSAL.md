# Proposal to the owner: `drums_present` (run `2026-12-23_drums_present_kick_runs`, 2026-12-23)

## What is proposed
Fill the empty signal `drums_present`: true while drums play, false when they stop. A light mode could then calm down when the drums leave and wake up when they return.

## Results on the ten check songs

| | This one | `kick_present` read instead |
|---|---|---|
| Drums reported when there are none | 8.5% | 18.4% |
| Drums missed | 6.2% | 2.5% |

Score out of 100: 95.0 on the songs tuned on, 89.5 on the check songs. Gate: no other signal got worse.

## What I ask you
Should it go into the main analyser?

## What this result does not tell you
- Without the look-ahead you want to drop: 18.8% and 4.4%, and about one second late. That number comes from a replay.
- It hears drums through their kick; hi-hats alone read as no drums.
- Pumped Up Kicks is wrong from 194 to 204 s, and Bohemian Rhapsody misses 36% of its drums.
- Only seven songs were checked by ear. Not tested with a microphone, cost not measured on the Raspberry Pi.
