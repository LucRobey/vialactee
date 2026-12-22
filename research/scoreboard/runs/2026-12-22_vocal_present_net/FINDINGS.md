# Findings of run `2026-12-22_vocal_present_net`

**Result.** On the ten check songs, in real time, the detector reports a voice 6.0% of the time when nobody sings (worst song: Nightcall, 20%), and misses 37% of the
singing. The plan asked for at most 10% and 30%: the first bar is met, the second is not. Balanced score 86.6 open (learned from, so flattering), 77.3 check. Gate passed. Kept in the lab.

![Song by song](SONGS_vocal_present.png)

## How it is measured
- Demucs and Open-Unmix each say when a voice is heard (its level within 15 dB of the mix, stretches of at least 1 s). Only the moments where both give the same answer count
  (`voice_truth.txt`). In Palladium that is 17% of the song, so its 0% says little. Nobody has listened to confirm these moments.
- Wrongly on: share of the time both tools say nobody sings and the detector says yes. Missed: the reverse. A song with under 10 s of agreed singing has no "missed" figure.
- "Real time": the answer as it comes out, without look-ahead. With the 5 s look-ahead the analyzer releases it 0.35 s early: 3.8% wrongly on, 34% missed.

## The mathematics
See the head of `research/experiments/models/VocalPresentAudioAnalyzer.py`: the shape of the 32 bands (logarithm, minus a 3 s average of the volume) goes through a layer of 48 values
and a gated recurrent unit of 48 values, 20 times a second. The answer turns on above +1.5 and off below 0. Learned by gradient descent on a yes / no cost, both answers weighing the same.

## What was tried (open songs, each left out of the learning; cost = (2 x wrongly on + missed) / 3, best alignment)

| Idea | Learned from | Cost |
|---|---|---|
| Straight line, trees, small network without memory on timbre and pitch | 9 songs | about 20 (both errors weighed the same) |
| The same without memory | 24 other songs | 20 to 24 |
| Network with memory, bands and pitch | 57 songs | 8.1 to 8.9 |
| Network with memory, bands only, 32 values | 57 songs | 7.6 to 8.0 |
| Network with memory, bands only, 48 values | 57 songs | 6.4 |

The three groups differ in the number of songs as well as in the method, so the gain cannot be given to memory alone. Pitch added nothing once there was a memory.

## Patterns
- Songs without a voice are read well: Flashback, Roadgame, Genesis and Plastic People stay between 0% and 1% wrongly on. The previous detector heard a voice in Flashback.
- The most missed singing is in Where Is My Mind (75%) and Stayin' Alive (51%). A guess, not tested: high or distant voices, rare in the learning songs.
- The gap between left-out open songs (14% missed) and check songs (37%) was not foreseen: the choice among about 14 networks, and of the thresholds, was made on eight songs with singing.
- It turns on 1.1 s late and off 0.55 s late (middle value, check songs, real time).

## What next
More varied songs to learn from. The music folder is used up; whole songs instead of extracts would add length, not variety.

## Not tested
Microphone, Raspberry Pi, and how it looks on lights. On this PC the whole listener step goes from 0.830 to 0.872 ms.
