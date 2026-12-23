# Proposal to the owner: `vocal_present` (run `2026-12-23_vocal_present_more_songs`)

## What is proposed
Fill `vocal_present` (someone sings, yes or no), knowing that it misses a third of the singing. One of the three bars of the plan is not met: 33% missed, for a bar of 30%.

## Results on the ten check songs, in real time

| | First detector | This one | Bar |
|---|---|---|---|
| Voice reported when nobody sings | 6.0% | 6.6% | 10% |
| Singing missed | 37.2% | 33.1% | 30% |

Gate: no other signal got worse.

## What I ask you
Should it go into the main analyser as it is, or stay in the lab until it misses less?

## What this result does not tell you
- It misses 72% of the singing of Where Is My Mind, and reports a false voice 22% of the time in Stayin' Alive.
- It switches more often than the voice really does.
- Only the moments where two separation tools agree count, and nobody has listened to them.
- Not tested with a microphone or on the Raspberry Pi. Nobody has seen it drive a light.
