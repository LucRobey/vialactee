# Findings of run `2026-12-08_bpm_harmonic_rhythm`: `bpm` (2026-12-08)

For the owner, who wants to follow the reasoning and the mathematics. Written for every run, proposed or dropped.
Explain every symbol. Only numbers that were measured; mark a made-up example as made up, and an explanation that
was not tested as a guess.

Stopped before any grade: the only measure that works needs a signal the front end does not compute
(`music/AudioIngestion.py`, locked). Every number below is an offline replay on the ten open tracks
(`tune_rhythm.py`); no candidate was graded, the check tracks were never played, so there is no check number and no
chart.

## What I found

1. **The bass does tell the two kinds of song apart, but the other way round from the guess.** While production's
   octave judge says "half", I measured how much the bass notes change at each boundary between two fast beats, and
   compared the boundaries of one parity (1-2, 3-4...) with the other (2-3, 4-5...). In the two really fast songs the
   bass changes mostly on one parity: the weaker parity is 51% (Message In A Bottle) and 59% (Piece of My Heart) of
   the stronger. In the two doubled slow songs it changes as much on both: 81% (Come Together) and 80% (Sucker for
   Pain). The guess said a slow song's bass changes once per slow beat, so on one parity only; in fact Come Together's
   riff and Sucker for Pain's sliding 808 move on every fast beat. (`tune_rhythm.py look_bass`, medians over 10 s
   windows.)
2. **Window by window the two kinds overlap; averaged over the song they do not.** A veto made on each 10 s window
   alone replays at 78.6 at best (production 77.3): each song it fixes is paid for by another. Averaged over about
   30 s, the same measure replays at **82.8**: Piece of My Heart right 20% -> 70% of its beats, Message In A Bottle
   90% -> 100%, Sucker for Pain unchanged at 90%, Come Together 60% -> 50%. (`replay`, `replay_slow`.)
3. **The analyzer has nothing that shows it.** The same parity measured on the front end's own chroma (12 pitch
   classes of the whole spectrum) gives 75% to 88% on all four songs, and on the four lowest bands' shape 52% to 69%
   in no useful order. Replayed as a veto, they give 74.2 to 77.6, never better than production. The 32 bands are
   too wide in the bass to see a note: the lowest covers 20 to 180 Hz, about three octaves.
4. **What else was measured and separates nothing** (while the judge says half): the snare's repeat every 2 against
   every 4 fast beats (Piece of My Heart 0.39, Come Together 0.69, the guess wanted the opposite order), the chord
   change between fast beats (2% to 4% on all four), the chord change between slow beats against fast beats.
5. **The evidence is two songs against two.** Three constants were chosen on those four songs (the parity
   threshold, the 30 s average, the 10 s window). Hotel California and Where Is My Mind (check tracks, doubled slow
   songs) were never looked at. A gain on the open tracks may not survive the check.

## The mathematics

The bass picture, measured offline from the audio (not available on the installation). At each tick k (60 a second)
the same 4096-sample window as the front end, its spectrum magnitudes between 45 Hz and 330 Hz, each frequency bin
added to its nearest note name:

    q_k[c]  =  Σ over bins f in [45, 330] Hz with note(f) = c  of  |X_k(f)|        c = 0..11 (C, C#, ... B)
    note(f) =  round(69 + 12·log2(f / 440)) mod 12

- `X_k(f)`: the Fourier transform of the Hann-windowed 4096 samples ending at tick k (93 ms of audio);
- `q_k`: 12 numbers, how much of each note name sounds in the bass at that moment.

Bass per fast beat. With B the analyzer's tempo (beats per minute), one fast beat lasts τ = 60·60/B ticks. Over the
last 10 s of arriving audio, the onset stream is folded on τ to find where the beats fall, and the window is cut into
consecutive beats starting 15% of a beat before each onset peak (so a note played on the beat stays inside one piece).
For each piece i, the mean bass picture Q_i (12 numbers).

Change across each boundary between two pieces, between 0 (the same notes) and 1 (nothing in common):

    c_i  =  1 − (Q_i · Q_{i+1}) / (‖Q_i‖ ‖Q_{i+1}‖)

Parity of the change: mean change at even boundaries against odd ones, the weaker over the stronger:

    P  =  min(mean c_even, mean c_odd) / max(mean c_even, mean c_odd)          between 0 and 1

P near 1: the bass changes as much on every fast beat; P low: it changes mostly every other fast beat.

Running average, updated 4 times a second while the judge says half, with a time constant of 30 s (each update moves
the average 1/120 of the way to the new value):

    A  ←  A + (0.25 / 30) · (P − A)

The veto, after production's judge (`music/TempoOctaveJudge.py`, unchanged):

    bpm  =  B / 2    if  judge.half  and  A ≥ 0.70
            B        otherwise

- `0.70`: fitted on the four songs; 0.65 replays 82.1, 0.60 replays 80.2. Halfway between the slow songs (0.80) and
  the fast ones (0.51 to 0.59).

The truth: the tempo of two beat trackers that agree (level M2), read at each truth beat; the score is the share of
those beats where the reported tempo is within 4% of the truth (half and double count as wrong). The replay reads the
tempo 5 s later than it was decided, as the speakers do. It ignores any effect of the tempo on the beats, which the
candidate would not have had anyway (only the reported number changes).

## One moment, worked through

Piece of My Heart (truth 162 BPM), audio arriving at 60 s. B = 163.9 BPM, the judge says half.

    25 boundaries in the 10 s window; changes c_i (rounded):
      0.006  0.15  0.01  0.04  0.033  0.071  0.211  0.055  0.01  0.087 ...
    mean on even boundaries 0.046, on odd ones 0.080
    P = 0.046 / 0.080 = 0.58
    running average A at that moment = 0.51  <  0.70   ->  keep 163.9 BPM (right)

Come Together (truth 84 BPM), audio arriving at 120 s. B = 169.7 BPM, the judge says half.

    mean change on even boundaries 0.065, on odd ones 0.072
    P = 0.065 / 0.072 = 0.90
    running average A = 0.82  ≥  0.70   ->  halve: 84.9 BPM (right)

## What was tried

All numbers are offline replays on the open tracks (`tune_rhythm.py`); production's replay gives 77.3 (its grade
gives 77.4). Nothing was graded.

| Variant | What decides "really fast" (keep B) | Score `bpm` open | Kept? |
|---|---|---|---|
| production | the judge alone | 77.3 | - |
| chord change rate (front-end chroma) | mean change between fast beats, slow against fast | not replayed: the four songs at 2% to 4%, no order | dropped |
| snare period | snare repeats every 2 fast beats, not every 4 | not replayed: order opposite to the idea | dropped |
| bass parity, each window alone | P < 0.60 / 0.65 / 0.70 / 0.75 on 10 s | 78.6 / 78.2 / 77.4 / 76.3 | dropped: windows overlap |
| same, 5 s window | as above | 77.8 / 77.4 / 76.6 / 75.9 | dropped |
| front-end chroma parity | P < 0.60..0.75, 10 s or 5 s, alone or averaged | 75.5 to 77.6 | dropped: available, but separates nothing |
| low-band shape parity (bands 0 to 3) | as above | 73.8 to 75.2 | dropped |
| **bass parity averaged** | A < 0.60 / 0.65 / 0.70, time constant 10 s | 79.3 / 80.6 / 80.5 | - |
| **bass parity averaged** | A < 0.60 / 0.65 / **0.70**, time constant 30 s | 80.2 / 82.1 / **82.8** | best, but needs a locked file |

Fitted constants: the threshold (0.65 to 0.70 within 0.7 point; 0.60 loses 2.6 points), the time constant (30 s
beats 10 s by 2.3 points), the 10 s window. All three were chosen on four songs.

## What is still open

- **The bass picture needs the front end.** `music/AudioIngestion.py` computes the spectrum and throws it away after
  the 16 bands, the 32 bands and the chroma. A bass chroma (12 more sums over about 25 bins, a few microseconds) would
  have to be added there, which is the owner's to approve. A candidate could compute its own spectrum, but that is a
  second 4096-point transform every tick on the Raspberry Pi, for a signal the owner calls low priority.
- **The 4096-sample window is short for bass notes.** Its bins are 10.8 Hz apart; at 50 Hz one semitone is 3 Hz, so a
  low note leaks into its neighbours. The measure still worked, probably through the bass's second and third
  harmonics (100 to 330 Hz). Not checked.
- **It is unproven beyond four songs.** Whether Hotel California and Where Is My Mind (doubled slow, check tracks)
  have an even bass is unknown. If the owner approves the bass chroma, the next run should grade it once and check it.
- Plastic People (4:3 of its tempo) is untouched by any of this.
