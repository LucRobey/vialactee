"""Does the light land on the beat when the sound is live, with no delay and only past sound?

The installation in a bar: the music comes from someone else's speakers, the microphone hears it when everybody does,
and music/LiveBeatPlanner.py guesses each beat before it comes. This script replays that road offline, on a made-up
clock, through the real connectors/Local_Microphone.py (preset `mic`: no look-ahead):

    the sound card delivers 1024 samples at a time; the audio task comes back 60 times a second, late by up to 8 ms;
    the display loop reads the beat 30 times a second; the picture leaves one frame later (core/Mode_master.py shows
    the previous frame) and the lamps take LAMP_S more. `led_latency` is set to the average of all that (LED_LATENCY).

What is graded is the instant the lamps light, against the beats of the music as heard in the room, exactly as the
scoreboard grades `beat` (50 ms, no-beat stretches left out).

    known    the 20 songs of research/truth
             for these, `bar` is the share of the beats with the right number in the bar
    new      10 songs nobody tuned on, drawn at random (seed 20261224) from the 49 others of assets/musics/mp3_files;
             their beats are those of one tracker (madmom), graded only where a second one (BeatNet) agrees within
             70 ms: runs/live_beat/new_songs.json
    mix      a DJ mix of 5 of the check songs, 60 s each, 8 s crossfades: also how long each new song takes to find
    room     20 songs again, 60 s each, with an echo and a noise 10 dB under the music, 20 dB quieter: a rough stand-in
             for a microphone in a room, not a measurement of one

Run from the repository root (about 2 minutes on 4 cores for everything; needs soundfile and scipy):
    python -m research.scoreboard.live_beat [known] [new] [mix] [room] [--jobs 4]
Writes runs/live_beat/scores.json. Pass mark (plan of 2026-12-23): average 80 or more, at most 2 songs under 65, a new
song found in 8 s; with a real microphone, average 70 or more.
"""
from __future__ import annotations

import argparse
import json
import types
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from research.scoreboard import grade
from research.scoreboard.live_path import CHUNK, REPO, SR, TRACKS, TRUTH, _Clock

OUT = Path(__file__).resolve().parent / "runs" / "live_beat"
AUDIO = REPO / TRACKS["audio_dir"]
DISPLAY_FPS, LAMP_S, TASK_LATE_S = 30.0, 0.03, 0.008
LED_LATENCY = 0.5 / DISPLAY_FPS + 1.0 / DISPLAY_FPS + LAMP_S
TOL_S = 0.05
BAR_READ_S = 0.08
MIX = (("08", 40.0), ("14", 60.0), ("18", 60.0), ("12", 40.0), ("10", 40.0))
MIX_SONG_S, MIX_FADE_S = 60.0, 8.0
FOUND_BEATS = 8                                 # a song is found from the first of 8 beats in a row lit, none in between


def replay(mono: np.ndarray, bars: Optional[List[Tuple[float, int]]] = None,
           kicks: Optional[List[Tuple[float, float, bool]]] = None) -> np.ndarray:
    """Play a song into the microphone. Returns the times the lamps light for a beat. `bars` receives, for each picture,
    when the lamps show it and its `bar_position`; `kicks` when, its `kick` and its `kick_present`."""
    from connectors.Local_Microphone import Local_Microphone
    from music.api import Listener
    from tools.listener_config import build_listener_infos

    infos = build_listener_infos()
    infos.update(fakeDelay=0.0, led_latency=LED_LATENCY)
    rng = np.random.default_rng(1)
    info = types.SimpleNamespace(currentTime=0.0, inputBufferAdcTime=0.0)
    lit: List[float] = []
    sent, end = 0, len(mono) / SR
    with _Clock() as clock:
        t0 = clock.t
        listener = Listener(infos)
        mic = Local_Microphone(listener, infos)
        for j in range(1, int(end * 60)):
            now = j / 60.0 + float(rng.uniform(0.0, TASK_LATE_S))
            while (sent + CHUNK) / SR <= now:
                sent += CHUNK
                clock.t = t0 + sent / SR                                 # the sound card calls when the chunk is full
                mic.audio_callback(mono[sent - CHUNK:sent].reshape(-1, 1), CHUNK, info, None)
            clock.t = t0 + now
            mic.step_analyzer()
            if j % 2 == 0:
                listener.begin_display_frame()
                if listener.is_beat:
                    lit.append(now + 1.0 / DISPLAY_FPS + LAMP_S)
                if bars is not None:
                    bars.append((now + 1.0 / DISPLAY_FPS + LAMP_S, listener.signals.bar_position or 0))
                if kicks is not None:
                    kicks.append((now + 1.0 / DISPLAY_FPS + LAMP_S, listener.signals.kick or 0.0, bool(listener.signals.kick_present)))
    return np.array(lit)


def known_beats(track_id: str) -> Tuple[np.ndarray, np.ndarray, List[Tuple[float, float]]]:
    """Beats, whether each may grade, and the no-beat stretches of one of the 20 songs."""
    truth = json.loads((TRUTH / f"{track_id}.json").read_text(encoding="utf-8"))
    beats = [b for b in truth["beats"] if b["main"] and not b["no_beat"]]
    return (np.array([b["t"] for b in beats]), np.array([b["level"] in grade.MAY_GRADE for b in beats]),
            [(r["start"], r["end"]) for r in truth["regions"].get("no_beat", [])])


def bar_score(bars: List[Tuple[float, int]], track_id: str) -> float:
    """Share of the beats whose number in the bar is right in the picture BAR_READ_S later (a beat may be lit up to 50 ms
    late). A beat whose number is not known yet counts as wrong."""
    beats = [b for b in json.loads((TRUTH / f"{track_id}.json").read_text(encoding="utf-8"))["beats"]
             if b["main"] and b["bar_pos"] and b["bar_pos_level"] in grade.MAY_GRADE]
    shown, number = np.array(bars).T
    at = np.clip(np.searchsorted(shown, [b["t"] + BAR_READ_S for b in beats], side="right") - 1, 0, None)
    return round(100 * float(np.mean(number[at] == [b["bar_pos"] for b in beats])), 1)


def score(lit: np.ndarray, beats: np.ndarray, ok: np.ndarray, no_beat: Any, seconds: float) -> Dict[str, float]:
    mask = grade.regions_to_mask(no_beat, int(seconds * 60) + 2, 60.0)
    lit = lit[lit < seconds]
    kept = lit[~mask[np.round(lit * 60).astype(int)]]
    s = grade.event_score(kept, beats, TOL_S, ok)
    return {"score": round(100 * s["f1"], 1), "offset_ms": round(s["offset_ms"], 1), "beats": s["n_truth"]}


def _load(path: Path) -> np.ndarray:
    from tools.choreography_probe import load_audio_mono
    return load_audio_mono(str(path))


def _file(track_id: str) -> str:
    return next(t["file"] for t in TRACKS["tracks"] if t["id"] == track_id)


def _in_a_room(x: np.ndarray) -> np.ndarray:
    from scipy.signal import fftconvolve
    rng = np.random.default_rng(7)
    n = int(0.9 * SR)                                                    # 0.9 s of echo, as loud as the direct sound
    tail = rng.standard_normal(n) * np.exp(-6.9 * np.arange(n) / n)
    tail[: SR // 100] = 0.0
    wet = fftconvolve(x, tail)[: len(x)]
    x = x + wet * np.std(x) / np.std(wet)
    f = np.fft.rfft(rng.standard_normal(len(x)))
    f[1:] /= np.sqrt(np.arange(1, len(f)))
    noise = np.fft.irfft(f, len(x))
    return (0.1 * (x + noise / np.std(noise) * np.std(x) * 10 ** -0.5)).astype(np.float32)


def run_known(track_id: str) -> Dict[str, Any]:
    mono = _load(AUDIO / _file(track_id))
    bars: List[Tuple[float, int]] = []
    row = score(replay(mono, bars), *known_beats(track_id), len(mono) / SR)
    return {"song": _file(track_id), **row, "bar": bar_score(bars, track_id)}


def run_room(track_id: str) -> Dict[str, Any]:
    a, d = 40.0, 60.0
    mono = _in_a_room(_load(AUDIO / _file(track_id))[int(a * SR):int((a + d) * SR)])
    beats, ok, no_beat = known_beats(track_id)
    k = (beats >= a) & (beats < a + d)
    return {"song": _file(track_id), **score(replay(mono), beats[k] - a, ok[k], [(p - a, q - a) for p, q in no_beat if q > a and p < a + d], d)}


def run_new(song: Dict[str, Any]) -> Dict[str, Any]:
    mono = _load(AUDIO / song["file"])
    r = score(replay(mono), np.array(song["beats"]), np.array(song["agreed"], dtype=bool), [], len(mono) / SR)
    return {"song": song["file"], **r, "trackers_agree": round(100 * float(np.mean(song["agreed"])))}


def run_mix(_: Any) -> Dict[str, Any]:
    fade = int(MIX_FADE_S * SR)
    out = np.zeros(int((len(MIX) * MIX_SONG_S + MIX_FADE_S) * SR), dtype=np.float32)
    ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
    for i, (tid, start) in enumerate(MIX):
        x = _load(AUDIO / _file(tid))[int(start * SR):int((start + MIX_SONG_S + MIX_FADE_S) * SR)].astype(np.float32)
        x[:fade] *= ramp
        x[-fade:] *= ramp[::-1]
        o = int(i * MIX_SONG_S * SR)
        out[o:o + len(x)] += x
    lit = replay(out)
    seconds = len(out) / SR
    all_beats, all_ok, all_none, found = [], [], [], []
    for i, (tid, start) in enumerate(MIX):                               # a song counts from the middle of its fade-in
        a = i * MIX_SONG_S + (MIX_FADE_S / 2 if i else 0.0)
        b = (i + 1) * MIX_SONG_S + MIX_FADE_S / 2
        beats, ok, no_beat = known_beats(tid)
        t = beats - start + i * MIX_SONG_S
        k = (t >= a) & (t < b)
        t = t[k]
        all_beats.append(t); all_ok.append(ok[k])
        all_none += [(max(a, p - start + i * MIX_SONG_S), min(b, q - start + i * MIX_SONG_S)) for p, q in no_beat
                     if q - start + i * MIX_SONG_S > a and p - start + i * MIX_SONG_S < b]
        pair, _off = grade.match_events(lit, t, TOL_S)
        n = FOUND_BEATS
        first = next((float(t[j]) for j in range(len(t) - n + 1)
                      if (pair[j:j + n] >= 0).all() and pair[j + n - 1] - pair[j] == n - 1), None)
        found.append({"song": _file(tid), "found_after_s": None if first is None else round(first - a, 1)})
    return {"song": "DJ mix", **score(lit, np.concatenate(all_beats), np.concatenate(all_ok), all_none, seconds), "songs": found}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("parts", nargs="*", default=[], help="known, new, mix, room (default: all)")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    parts = args.parts or ["known", "new", "mix", "room"]
    ids = [t["id"] for t in TRACKS["tracks"]]
    jobs = {"known": (run_known, ids), "new": (run_new, []), "mix": (run_mix, [None]), "room": (run_room, ids)}
    if "new" in parts:
        jobs["new"] = (run_new, json.loads((OUT / "new_songs.json").read_text(encoding="utf-8"))["songs"])
    dest = OUT / "scores.json"
    results = json.loads(dest.read_text(encoding="utf-8")) if dest.exists() else {}
    with ProcessPoolExecutor(args.jobs) as pool:
        waiting = {p: [pool.submit(jobs[p][0], x) for x in jobs[p][1]] for p in parts}
        for part, futures in waiting.items():
            rows = results[part] = [f.result() for f in futures]
            print(f"\n{part}: average {np.mean([r['score'] for r in rows]):.1f}, {sum(r['score'] < 65 for r in rows)} under 65")
            for r in rows:
                print(f"  {r['score']:5.1f}  {r['offset_ms']:+5.0f} ms  {r['song']}" + (f"  bar {r['bar']:.0f}" if "bar" in r else "") + (f"  {r['songs']}" if "songs" in r else ""))
            if "bar" in rows[0]:
                print(f"  number of the beat in the bar: average {np.mean([r['bar'] for r in rows]):.1f}")
            dest.write_text(json.dumps(results, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
