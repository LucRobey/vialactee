# 2026-12-29: music lab, one ear for the four families (M50)

> **Agent / Model:** Claude  
> **Status:** COMPLETED; approved by the owner on 2026-12-29  
> **Commits:** with this log

- `music/FamilyEar.py`: one small network that hears voice, bass, other instruments, drums and the level of the voice, learned from 142 songs and the ten open ones (93 of them separated for this run by `family_songs.py`).
- Check songs, before and now: `vocal_level` 70.0 to 75.9; `bass_present` 87.3 to 87.8 and `layers` 60.8 to 61.1, no real difference.
- False voices are not rarer: 5.5% of the time without a voice, 5.1% before. Next.
- `music/VocalLevelNet.npz` is gone: `VocalLevelSignal` now reads the ear.
- Proof: 20 songs replayed (339,022 moments), identical to the graded version; only these three signals move, and with no look-ahead too.
