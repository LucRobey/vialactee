"""Does the live beat work as well through a real sound input as from the song files?

Plays excerpts of the 20 known songs on a sound output of this computer, in real time, and listens to them through the
real road of `python Main.py --live computer|aux|usb` (config/Configuration_manager.py, connectors/Local_Microphone.py,
connectors/Computer_sound.py). The lights are graded as in live_beat.py; the same excerpts are then read straight from
the files and graded in the same way.

No computer clock says when a sound is really heard: on luc's PC the same road shifted from 105 to 347 ms with the way
the music was played. So the constant shift is taken out (one for all the songs of an input, printed as `shift`; the
files get theirs too) and what is graded is whether the beats are right and steady. The shift itself has to be measured
with a slow-motion video of a lamp and the speaker, and goes into `live_input_latency`.

    computer    --play-to is the output the music comes out of; the program records that same output
    aux, usb    --play-to is an output wired to the input (a cable from the headphone jack to the aux or USB input), or
                a virtual cable for a silent test: --play-to "CABLE Input" --name "CABLE Output"

Run from the repository root, on the computer with the inputs (as long as the excerpts last):
    python -m research.scoreboard.live_input computer --play-to "Speakers"
    python -m research.scoreboard.live_input usb --play-to "Headphones" --name "USB Audio" --songs 5
Writes runs/live_input/<input>.json. Pass mark (proposed 2026-12-24): at most 5 points under the files, shift taken out.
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
SHIFTS_S = np.arange(-0.2, 0.2001, 0.005)


class Player:
    """Plays a song on an output and knows which instant of it leaves the computer now."""

    def __init__(self, mono: np.ndarray, device: Optional[str]) -> None:
        import sounddevice as sd
        self.mono, self.at, self.zero = mono, 0, None               # zero: clock time at which sample 0 leaves
        self.starts: List[float] = []
        index, extra = _output(sd, device)
        self.stream = sd.OutputStream(device=index, samplerate=SR, channels=2, callback=self._fill, latency="low", extra_settings=extra)

    def _fill(self, out: np.ndarray, frames: int, times: Any, status: Any) -> None:
        self.starts.append(time.time() + times.outputBufferDacTime - times.currentTime - self.at / SR)
        self.zero = float(np.median(self.starts[-200:]))
        part = self.mono[self.at:self.at + frames]
        out[:len(part)] = part[:, None]
        out[len(part):] = 0.0
        self.at += frames


def _output(sd: Any, name: Optional[str]) -> Tuple[Optional[int], Any]:
    """The output named so, by WASAPI on Windows: its delay is the shortest and the steadiest."""
    if name is None:
        return None, None
    apis = [a["name"] for a in sd.query_hostapis()]
    found = [(apis[d["hostapi"]] != "Windows WASAPI", i) for i, d in enumerate(sd.query_devices())
             if d["max_output_channels"] > 0 and name.lower() in d["name"].lower()]
    if not found:
        raise SystemExit(f"No output named '{name}'")
    other, index = min(found)
    return index, None if other else sd.WasapiSettings(auto_convert=True)


def best_shift(runs: List[Tuple[np.ndarray, Any]]) -> Tuple[float, List[Dict[str, float]]]:
    """The one shift that suits all the songs best, and their scores without it."""
    tried = [[score(lit[lit >= s] - s, *truth) for lit, truth in runs] for s in SHIFTS_S]
    means = np.array([np.mean([r["score"] for r in rows]) for rows in tried])
    good = np.flatnonzero(means >= means.max() - 0.5)                   # a flat top: its middle
    k = int(good[len(good) // 2])
    return float(SHIFTS_S[k]), tried[k]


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
    parser.add_argument("--latency", type=float, default=0.0, help="live_input_latency to use, in seconds: try the shift found")
    parser.add_argument("--songs", type=int, default=20)
    parser.add_argument("--seconds", type=float, default=60.0)
    args = parser.parse_args()

    from config.Configuration_manager import resolve_audio_config
    from tools.listener_config import build_listener_infos
    infos = build_listener_infos()
    infos.update(audio_preset=f"live_{args.input}", live_input_name=args.name, live_input_latency={args.input: args.latency})
    infos = resolve_audio_config(infos)
    infos.update(led_latency=LED_LATENCY, audio_output_latency=0.0)

    songs, heard, read = [], [], []
    for track in TRACKS["tracks"][:args.songs]:
        a, d = START_S, args.seconds
        mono = _load(AUDIO / _file(track["id"]))[int(a * SR):int((a + d) * SR)]
        beats, ok, no_beat = known_beats(track["id"])
        k = (beats >= a) & (beats < a + d)
        truth = (beats[k] - a, ok[k], [(p - a, q - a) for p, q in no_beat if q > a and p < a + d], d)
        lit, seen = asyncio.run(listen(mono, dict(infos), args.play_to))
        songs.append({"song": _file(track["id"]), **seen})
        heard.append((lit, truth))
        read.append((replay(mono), truth))
        print(f"  heard {songs[-1]['song']}: {len(lit)} beats lit, {len(read[-1][0])} from the file", flush=True)
    (shift, a_scores), (file_shift, b_scores) = best_shift(heard), best_shift(read)
    for row, h, r in zip(songs, a_scores, b_scores):
        row.update(score=h["score"], offset_ms=h["offset_ms"], from_file=r["score"])
        print(f"  {h['score']:5.1f} (file {r['score']:5.1f})  {h['offset_ms']:+5.0f} ms  {row['song']}")
    mean, file_mean = (round(float(np.mean([r[key] for r in songs])), 1) for key in ("score", "from_file"))
    print(f"{args.input}: average {mean}, from the files {file_mean}, difference {mean - file_mean:+.1f}; "
          f"shift {1000 * shift:+.0f} ms (files {1000 * file_shift:+.0f} ms)")
    OUT.mkdir(parents=True, exist_ok=True)
    result = {"play_to": args.play_to, "name": args.name, "latency": args.latency, "average": mean, "from_files": file_mean,
              "shift_ms": round(1000 * shift), "files_shift_ms": round(1000 * file_shift), "songs": songs}
    (OUT / f"{args.input}.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
