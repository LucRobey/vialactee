# 2026-12-23: why the singing after 2:40 in Where Is My Mind is missed

> **Agent / Model:** Claude  
> **Status:** COMPLETED (diagnosis, then one lab run, dropped)  
> **Commits:** one, on main, notes and lab files only (the owner asked for the push)

Scripts and picture: `research/analyzer_trials/voice_held_notes/` (`probe.py` first).

- **Not hidden by the instruments.** Voice alone given to the detector: the part after 160 s is heard 36% of the time, against 72% before 105 s and 95% from 105 to 160 s. The 32-band network says no (median score -4.2), the finer-notes network says yes (+4.6).
- **The kind of voice.** The missed phrases are mostly an "ooh" held on one note (median 636 Hz, moving 1.3 semitones; heard phrases: 320 Hz, 7.5 semitones), with little above 1 kHz (-12.6 dB of its energy, against -3.5). The same sound at 16 s and 22 s is missed too. A few late phrases are missed for another reason (165 to 171 s: heard on the voice alone, so there the instruments do hide it).
- **Elsewhere.** Ten open songs, networks that never heard the song: held and dark voices 41% heard (only 9 s of them), moving and dark 57% (27 s), all bright ones 92% or more.
- **Other mixes of the two scores** (`rule.py`): the finer notes alone would miss 39% of this song instead of 62%, but false voices on the learning songs outside the truth go from 3.4% to 4.7%. None is better everywhere.
- Limit: this looked closely at a check song, so 04 is no longer a blind check for the voice.

## The lab run that followed

[`2026-12-23_vocal_present_held_notes`](../research/scoreboard/runs/2026-12-23_vocal_present_held_notes/FINDINGS.md): made-up held voices and instruments added to the learning songs. Dropped before the check: at the same false voices, 15% of the ending heard at best with the two networks together, against 6%, where 30% was asked. Production is unchanged.
