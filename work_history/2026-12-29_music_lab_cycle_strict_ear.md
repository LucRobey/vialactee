# 2026-12-29: music lab, a second ear strict about false voices (M52)

> **Agent / Model:** Claude  
> **Status:** COMPLETED; approved by the owner and in the main analyser  
> **Commits:** with this log

- A second network like `music/FamilyEar.py`, for which a voice heard where there is none cost 12 times more; `vocal_level` is the mean of both.
- Check songs: false voices 5.5% to 4.2%, score 75.9 to 76.6. Flashback gets worse (6 to 12%).
- The owner said yes the same day. `music/FamilyEar.py` takes its weights as an argument, `music/StrictEarNet.npz` is the second set, and
  `music/VocalLevelSignal.py` takes the mean. The older network stays: it also feeds `bass_present`.
- Replay of the 20 songs (339,022 moments): identical to the graded candidate; with live sound (no look-ahead) only `vocal_level` moves.
