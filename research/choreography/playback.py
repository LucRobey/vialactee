"""How the lab plays a song to the analyzer: live by default, or with a look-ahead when asked.

The owner decided on 2026-12-30 that the installation runs on live sound. So the lab plays every song live unless
`lookahead_s` is given (for a place where the installation plays the music itself and can delay it).

Live means that nothing comes early and that nothing is free. At each tick the analyzer gets the 4096 samples that
have just been played, one tick late for the sound card, and the light it asks for appears `LAMP_TICKS` later.
The Listener is told both delays, as on the installation, so that its live beat, kick and snare aim at the lamps.
Everything it answers instead of guessing (a level, a voice, a chord) is seen about 0.15 s late, or more.

With a look-ahead the analyzer hears each sound `lookahead_s` before the speakers play it, and nothing is late.
"""
from __future__ import annotations

from typing import Any

import numpy as np

from research.choreography.feeds import FPS

LOOKAHEAD_S: float = 5.0        # what the presets that play the music themselves can use
CARD_TICKS: int = 1             # sound card: about 15 ms
LAMP_TICKS: int = 5             # from the analyzer's answer to the light: display loop, network, lamps (about 0.08 s)
HALF_WINDOW: int = 2048         # half the samples the analyzer looks at


def frame_shift(lookahead_s: float = 0.0) -> int:
    """Tick k draws the picture that the room sees at frame k - shift of the song."""
    return int(round(lookahead_s * FPS)) if lookahead_s > 0.0 else -LAMP_TICKS


def open_listener(lookahead_s: float = 0.0) -> Any:
    """The production Listener, told how the song will be played."""
    from music.api import Listener
    from tools.listener_config import build_listener_infos

    infos = build_listener_infos()
    infos["fakeDelay"] = float(lookahead_s)
    if lookahead_s <= 0.0:
        infos["led_latency"] = LAMP_TICKS / FPS
        infos["audio_output_latency"] = 0.0
    listener = Listener(infos)
    listener.dynamic_audio_latency = 0.0 if lookahead_s > 0.0 else HALF_WINDOW / 44100.0 + CARD_TICKS / FPS
    return listener


def play_tick(listener: Any, mono: np.ndarray, k: int, clock: Any, lookahead_s: float = 0.0) -> None:
    """One tick of the analyzer, k ticks after the first sound of the song reached it."""
    from tools.choreography_probe import HOP, step_listener

    centre = k * HOP if lookahead_s > 0.0 else (k - CARD_TICKS) * HOP - HALF_WINDOW
    step_listener(listener, mono, centre, clock)
