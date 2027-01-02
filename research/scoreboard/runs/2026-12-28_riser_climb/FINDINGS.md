# Findings of run `2026-12-28_riser_climb`: `riser` (2026-12-28)

## What I found
1. **On songs never tuned on, it finds 13 of the 18 clear climbs, with 4 false alarms in 48 minutes**: F1 74. The same answers moved in time: 24.
2. **The old truth was mostly not risers.** It looked at the brightness of the whole mix, which also climbs when the bass stops; other ways to measure brightness rarely agreed. The new one (`research/truth/risers.py`) takes the voice out with two separation models, looks above 300 Hz, and needs four measurements to agree: 43 climbs in 20 songs.
3. **Most answers cannot be judged.** Of its 60 answers on the check songs, 13 fall on a clear climb, 4 on nothing, and 43 where only some of the four measurements climb: neither right nor wrong.
4. **It cannot be early.** A climb is sure after 3.5 s. With live sound the answer comes when a short climb is nearly over; only a long one (Genesis, Nobody Rules the Streets, Plastic People: 8 to 10 s) leaves time to follow it.

![riser](TRACKS_riser.png)

Weakest: Sweet Child O' Mine 0 of 3, Message In A Bottle 0 of 2, Stayin' Alive and Nightcall 0 of 1. The official means (66.8 and 65.6) average songs that hold 1 to 5 climbs each.

## The mathematics

    x(t)   = sum B_b log2 f_b / sum B_b over the bands from 300 Hz to 16 kHz, smoothed over 0.3 s          octaves
    line through the last 3.5 s of x:  slope s,  rise = 3.5 s,  steady = s^2 sum(t^2) / sum((x - mean)^2)
    riser  = rise > 0.4 octave and steady > 0.75

`steady` is the share of the variance the line explains: a jump is not a climb.

## Reliability
- 18 climbs is a small number: 74 could be 55 or 88 on other songs.
- The candidate and the truth measure the same kind of thing (the middle of the spectrum), on different sounds: the live one keeps the voice. A sung phrase that opens can pass for a riser.
- Nobody has checked the climbs by ear.
