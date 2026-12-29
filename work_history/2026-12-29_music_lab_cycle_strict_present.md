# 2026-12-29: music lab, the strict ear votes on `vocal_present` (M53)

> **Agent / Model:** Claude  
> **Status:** COMPLETED; approved by the owner and in the main analyser  
> **Commits:** with this log

- No new network: the strict ear and the voice level vote with the two networks of `music/VocalPresentSignal.py`.
- Check songs with live sound: false voices 4.7% to 4.0%, missed singing 32.7% to 29.5%; score 80.4 to 83.6, of which about half is Flashback (5 s of singing). Sugar gets worse.
- The owner said yes the same day. The vote is in `music/VocalPresentSignal.py`, which receives the two ears from the main analyser. Without them it answers as before.
- Replay of the 20 songs (339,022 moments): identical to the graded candidate; only `vocal_present` and `layers` move, with and without look-ahead.
