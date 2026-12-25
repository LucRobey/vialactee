"""
music/SoundPresence.py - Is there any music at all? (`listener.sound_heard`)

The other signals adapt to the level of the music, so after a while the hum of an unplugged cable looks like music to
them. This one works on a fixed scale, on the energy between 250 and 8000 Hz (`AudioIngestion.sound_db`, dB under full
scale; mains hum is mostly lower). A moment is quiet when it is
- under a floor: FLOOR_BELOW dB under the usual loud level of the music, kept between FLOOR_MIN and FLOOR_MAX, or
- a hum: HUM_BELOW dB under the loud level and changing by less than HUM_RANGE dB during HUM_TICKS.

After HUSH_TICKS of quiet, or of a level that does not move, no beat is played any more. After GONE_TICKS the sound is declared gone and the calm look
comes (core/CalmLook.py). It is back after BACK_TICKS well above the quiet, so a click in a cable does not count.

One silence is at most one change of song, and no change of verse: the analyzer alone announces a new song every 5 s of
silence, and the show would keep changing behind the calm look.

With the 5 s look-ahead the answer waits 5 s, like the music in the speakers. When the sound card itself stops
(`listener.audio_lost`) the speakers stop too, and it does not wait.

Measured on the 70 songs of the repository: work_history/2026-12-25_no_sound.md. AXIOM-02: arrays made in __init__.
"""
from __future__ import annotations

from typing import Any

import numpy as np

FPS: float = 60.0
FLOOR_BELOW: float = 42.0
FLOOR_MIN: float = -75.0
FLOOR_MAX: float = -55.0
HUM_BELOW: float = 15.0
HUM_RANGE: float = 2.0
HUM_TICKS: int = 90
HUM_RANGE_SOON: float = 1.5     # over HUSH_TICKS: enough to hold the beats, not to call the calm look
USUAL_LOUD: float = -20.0       # assumed until music has been heard
LOUD_FALL: float = 0.1 / FPS    # the loud level comes down 0.1 dB a second, only while there is music
HUSH_TICKS: int = 30            # 0.5 s
GONE_TICKS: int = 90            # 1.5 s
BACK_TICKS: int = 18            # 0.3 s
BACK_ABOVE: float = 6.0         # dB over the quiet heard so far
_MUSIC, _HUSH, _GONE = 0, 1, 2


class SoundPresence:
    """One call per analyzer tick. Read `heard`."""

    def __init__(self, lookahead_seconds: float) -> None:
        self._recent = np.zeros(HUM_TICKS)
        self._latest = np.zeros(HUSH_TICKS)
        self._ring = np.zeros(max(1, int(round(lookahead_seconds * FPS))), dtype=np.uint8)
        self.reset()

    def reset(self) -> None:
        self.heard: bool = True         # at speaker time
        self.hush: bool = False         # no beat may be played
        self._recent.fill(0.0)
        self._latest.fill(0.0)
        self._ring.fill(_MUSIC)
        self._at = 0
        self._ticks = 0
        self._loud = USUAL_LOUD
        self._quiet_db = FLOOR_MIN      # level of the quiet, once the sound is gone
        self._quiet = 0                 # ticks of quiet in a row
        self._back = 0                  # ticks of sound since it was gone; a quiet tick takes one off
        self._gone = False
        self._lost = False
        self._change_spent = True       # this silence has had its change of song; True until there is some sound

    def tick(self, ingestion: Any, analyzer: Any, lost: bool) -> None:
        """After the analyzer's own tick: takes back the beats that fall in a silence."""
        db = ingestion.sound_db
        if db is None:                  # nothing listens to a sound card or a file
            return
        now = self._listen(db)
        self._hold_changes(analyzer, now)
        if lost and not self._lost:
            self._ring.fill(_HUSH)      # what was still to be played will never be
        self._lost = lost
        i = self._at
        shown = int(self._ring[i])
        self._ring[i] = now
        self._at = (i + 1) % len(self._ring)
        if lost or len(self._ring) == 1:
            shown = now
        self.heard = shown != _GONE
        self.hush = shown != _MUSIC
        if self.hush:
            analyzer.is_beat = analyzer.is_real_beat = analyzer.is_dropped_beat = False

    def _hold_changes(self, analyzer: Any, now: int) -> None:
        """Changes are flagged at the time of the analyzer, before the look-ahead: `now`, not what is shown."""
        if now == _MUSIC:
            if self._quiet == 0:
                self._change_spent = False
            return
        if now == _GONE:
            analyzer.is_verse_chorus_change = False
            if self._change_spent:
                analyzer.is_song_change = False
        if analyzer.is_song_change:
            self._change_spent = True

    def _listen(self, db: float) -> int:
        self._recent[self._ticks % HUM_TICKS] = self._latest[self._ticks % HUSH_TICKS] = db
        self._ticks += 1
        floor = min(FLOOR_MAX, max(FLOOR_MIN, self._loud - FLOOR_BELOW))
        if self._gone:
            if db > max(floor, self._quiet_db + BACK_ABOVE):
                self._back += 1
            else:
                self._back = max(0, self._back - 1)
                self._quiet_db += 0.05 * (db - self._quiet_db)
            if self._back < BACK_TICKS:
                return _GONE
            self._gone = False
            self._quiet = self._back = 0
        steady = (db < self._loud - HUM_BELOW and self._ticks >= HUSH_TICKS
                  and float(self._latest.max() - self._latest.min()) < HUM_RANGE_SOON)
        hum = steady and self._ticks >= HUM_TICKS and float(self._recent.max() - self._recent.min()) < HUM_RANGE
        self._quiet = self._quiet + 1 if db < floor else 0
        if hum or self._quiet >= GONE_TICKS:
            self._gone = True
            self._quiet_db = max(FLOOR_MIN, db)
            return _GONE
        if self._quiet == 0:
            self._loud = max(db, self._loud - LOUD_FALL)
        return _HUSH if steady or self._quiet >= HUSH_TICKS else _MUSIC
