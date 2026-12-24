"""Does the live beat work as well through a real sound input as from the song files?

Plays excerpts of the 20 known songs on a sound output of this computer, in real time, and listens to them through the
real road of `python Main.py --live computer|aux|usb` (config/Configuration_manager.py, connectors/Local_Microphone.py,
connectors/Computer_sound.py). The lights are graded as in live_beat.py, against the instant the sound card says each
beat leaves the computer; the same excerpts are then read straight from the files and graded in the same way.

    computer    --play-to is the output the music comes out of; the program records that same output
    aux, usb    --play-to is an output wired to the input (a cable from the headphone jack to the aux or USB input), or
                a virtual cable for a silent test: --play-to "CABLE Input" --name "CABLE Output"

Run from the repository root, on the computer with the inputs (as long as the excerpts last):
    python -m research.scoreboard.live_input computer --play-to "Speakers"
    python -m research.scoreboard.live_input usb --play-to "Headphones" --name "USB Audio" --songs 5
Writes runs/live_input/<input>.json. Pass mark (proposed 2026-12-24): at most 5 points under the files.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from research.scoreboard.live_beat import (AUDIO, DISPLAY_FPS, LAMP_S, LED_LATENCY, SR, TRACKS, _file, _load,
                                           known_beats, replay, score)

OUT = Path(__file__).resolve().parent / "runs" / "live_input"
START_S = 40.0


class Player:
    """Plays a song on an output and knows which instant of it leaves the computer now."""

    def __init__(self, mono: np.ndarray, device: Optional[str]) -> None:
        import sounddevice as sd
        self.mono, self.at, self.zero = mono, 0, None               # zero: clock time at which sample 0 leaves
        self.starts: List[float] = []
        self.stream = sd.OutputStream(device=_output(sd, device), samplerate=SR, channels=2, callback=self._fill)

    def _fill(self, out: np.ndarray, frames: int, times: Any, status: Any) -> None:
        self.starts.append(time.time() + times.outputBufferDacTime - times.currentTime - self.at / SR)
        self.zero = float(np.median(self.starts[-200:]))
        part = self.mono[self.at:self.at + frames]
        out[:len(part)] = part[:, None]
        out[len(part):] = 0.0
        self.at += frames


def _output(sd: Any, name: Optional[str]) -> Optional[int]:
    if name is None:
        return None
    for i, d in enumerate(sd.query_devices()):
        if d["max_output_channels"] > 0 and name.lower() in d["name"].lower():
            return i
    raise SystemExit(f"No output named '{name}'")


async def listen(mono: np.ndarray, infos: Dict[str, Any], play_to: Optional[str]) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Play a song and listen to it. Returns the instants of the song at which the lamps light for a beat."""
    from connectors.Local_Microphone import Local_Microphone
    from music.api import Listener

    listener = Listener(infos)
    mic = Local_Microphone(listener, infos)
    task = asyncio.create_task(mic.listen_forever())
    lit, ages = [], []
    try:
        await asyncio.sleep(1.0)
        if listener.audio_stream_state != "running":
            raise SystemExit(f"The input did not start: {listener.audio_stream_error}")
        player = Player(mono, play_to)
        with player.stream:
            while player.at < len(mono):
                await asyncio.sleep(1.0 / DISPLAY_FPS)
                listener.begin_display_frame()
                ages.append(listener.dynamic_audio_latency)
                if listener.is_beat and player.zero is not None:
                    lit.append(time.time() - player.zero + 1.0 / DISPLAY_FPS + LAMP_S)
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
    return np.array(lit), {"sound_age_ms": round(1000 * float(np.median(ages[len(ages) // 2:]))),
                           "loudest": round(float(np.abs(mic.audio_data).max()), 3)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("input", choices=("computer", "aux", "usb"))
    parser.add_argument("--play-to", default=None, help="part of the name of the output to play on (default: the system's)")
    parser.add_argument("--name", default=None, help="part of the name of the input, as --live-name")
    parser.add_argument("--songs", type=int, default=20)
    parser.add_argument("--seconds", type=float, default=60.0)
    args = parser.parse_args()

    from config.Configuration_manager import resolve_audio_config
    from tools.listener_config import build_listener_infos
    infos = build_listener_infos()
    infos.update(audio_preset=f"live_{args.input}", live_input_name=args.name)
    infos = resolve_audio_config(infos)
    infos.update(led_latency=LED_LATENCY, audio_output_latency=0.0)

    rows = []
    for track in TRACKS["tracks"][:args.songs]:
        a, d = START_S, args.seconds
        mono = _load(AUDIO / _file(track["id"]))[int(a * SR):int((a + d) * SR)]
        beats, ok, no_beat = known_beats(track["id"])
        k = (beats >= a) & (beats < a + d)
        truth = (beats[k] - a, ok[k], [(p - a, q - a) for p, q in no_beat if q > a and p < a + d], d)
        lit, seen = asyncio.run(listen(mono, dict(infos), args.play_to))
        heard, read = score(lit, *truth), score(replay(mono), *truth)
        rows.append({"song": _file(track["id"]), **heard, **seen, "from_file": read["score"]})
        print(f"  {heard['score']:5.1f} (file {read['score']:5.1f})  {heard['offset_ms']:+5.0f} ms  "
              f"sound {seen['sound_age_ms']} ms old  {rows[-1]['song']}", flush=True)
    heard, read = (float(np.mean([r[key] for r in rows])) for key in ("score", "from_file"))
    print(f"{args.input}: average {heard:.1f}, from the files {read:.1f}, difference {heard - read:+.1f}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{args.input}.json").write_text(json.dumps({"play_to": args.play_to, "name": args.name, "average": round(heard, 1),
                                                        "from_files": round(read, 1), "songs": rows}, indent=1, ensure_ascii=False) + "\n",
                                            encoding="utf-8")


if __name__ == "__main__":
    main()
