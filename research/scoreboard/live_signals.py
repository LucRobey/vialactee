"""
research/scoreboard/live_signals.py - Are the snare, the bar and the breaks right at the lamps, with live sound and no delay?

Plays the 20 songs through the real Local_Microphone with no look-ahead (live_beat.replay) and grades what the lamps show:

    snare          a picture with a snare within 50 ms of a real one: hits, misses, false alarms (F1)
    bar_position   share of the beats with the right number, read 50 ms after the beat
    breakdown      half "right while the kick is away", half "right while it is not"; and how long after the kick's return it ends

music/LiveSnare.py, music/LiveBreakdown.py and the live part of music/BarPositionSignal.py were set on the ten open songs of
split.json; the ten check songs are kept apart.

    PY -m research.scoreboard.live_signals open|check|all      about a minute for each half with 4 workers

Writes runs/live_signals/scores.json.
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

from research.scoreboard import grade
from research.scoreboard.live_beat import AUDIO, TOL_S, _file, _load, replay
from research.scoreboard.live_path import TRUTH

OUT = Path(__file__).resolve().parent / "runs" / "live_signals" / "scores.json"
SPLIT = json.loads((Path(__file__).resolve().parent / "split.json").read_text(encoding="utf-8"))
FPS = 60.0
SLOTS = ("snare", "bar_position", "breakdown")
SONG_END_S = 8.0               # a break that lasts to the end of the song has no return


def run(track_id: str) -> Dict[str, Any]:
    truth = json.loads((TRUTH / f"{track_id}.json").read_text(encoding="utf-8"))
    pictures: List[tuple] = []
    replay(_load(AUDIO / _file(track_id)), watch=(SLOTS, pictures))
    shown, snare, bar, away = np.array(pictures, dtype=float).T
    real = truth["drums"]["pieces"].get("snare", [])
    s = grade.event_score(shown[snare > 0.0], [r[0] for r in real], TOL_S, [r[2] in grade.MAY_GRADE for r in real])
    at = lambda t: np.clip(np.searchsorted(shown, t, side="right") - 1, 0, None)
    beats = [b for b in truth["beats"] if b["main"] and not b["no_beat"] and b["bar_pos"] and b["bar_pos_level"] in grade.MAY_GRADE]
    right = bar[at(np.array([b["t"] for b in beats]) + TOL_S)] == np.array([b["bar_pos"] for b in beats]) if beats else np.zeros(0)
    n = int(truth["track"]["duration"] * FPS)
    breaks = [(r["start"], r["end"]) for r in truth["regions"].get("breakdown", [])]
    b = grade.state_score(away[at(np.arange(n) / FPS)] > 0.0, grade.regions_to_mask(breaks, n, FPS), FPS)
    ends = shown[1:][(away[1:] <= 0.0) & (away[:-1] > 0.0)]
    late = [min((float(e - t) for e in ends if e > t - 0.5), default=float("nan")) for _, t in breaks if t < n / FPS - SONG_END_S]
    number = lambda v: None if not np.isfinite(v) else round(100 * float(v), 1)
    return {"id": track_id, "song": _file(track_id), "snare": number(s["f1"]), "offset_ms": round(float(np.nan_to_num(s["offset_ms"])), 1),
            "bar_position": number(np.mean(right)) if len(right) else None, "breakdown": number(b["balanced"]),
            "return_late_s": [round(x, 1) for x in late if np.isfinite(x)]}


def main() -> None:
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    saved = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    for half in (("open", "check") if which == "all" else (which,)):
        with ProcessPoolExecutor(4) as pool:
            rows = list(pool.map(run, SPLIT[half]))
        mean: Dict[str, Any] = {k: round(float(np.mean([r[k] for r in rows if r[k] is not None])), 1) for k in SLOTS}
        late = [x for r in rows for x in r["return_late_s"]]
        mean["return_late_s_median"] = round(float(np.median(late)), 1) if late else None
        saved[half] = {"mean": mean, "tracks": rows}
        for r in rows:
            print(half, r)
        print(half, "MEAN", mean)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(saved, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
