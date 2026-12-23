# Proposal to the owner: `vocal_present` with finer notes (run `2026-12-23_vocal_present_fine_notes`)

## What is proposed
Replace the detector of `vocal_present` by the average of itself and a second network that hears finer notes. One of the three bars of the plan is still not met: 33% of the singing is missed, for a bar of 30%.

## Results on the ten check songs, in real time

| | In production | This one | Bar |
|---|---|---|---|
| Voice reported when nobody sings | 6.6% | 4.7% | 10% |
| Singing missed | 33.1% | 32.8% | 30% |

Gate: no other signal got worse.

## What I ask you
Should it replace the version in the main analyser?

## What this result does not tell you
- It misses more singing than production in Stayin' Alive (52% against 37%) and Nobody Rules the Streets (48% against 32%).
- It costs more time per tick; not measured on the Raspberry Pi.
- Only the moments where two separation tools agree count, and nobody has listened to them.
- Not tested with a microphone. Nobody has seen it drive a light.
