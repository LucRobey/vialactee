"""
research/scoreboard/live_kick.py - Is the kick lit in time with live sound and no delay?

Plays songs through the real Local_Microphone with no look-ahead (live_beat.replay), as a computer, aux or USB input does,
and grades `kick` and `kick_present` at the lamps:

    kick           a picture with a kick within 50 ms of a real one: hits, misses, false alarms (F1)
    kick_present   half "right while the kick keeps coming", half "right while it does not"

The settings of music/LiveKick.py were chosen on the ten open tracks of split.json; the ten check tracks are kept apart.

    PY -m research.scoreboard.live_kick open|check|all      about a minute for each half with 4 workers

Writes runs/live_kick/scores.json.
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict

import numpy as np

from research.scoreboard import grade
from research.scoreboard.live_beat import AUDIO, TOL_S, _file, _load, replay
from research.scoreboard.live_path import TRUTH

OUT = Path(__file__).resolve().parent / "runs" / "live_kick" / "scores.json"
SPLIT = json.loads((Path(__file__).resolve().parent / "split.json").read_text(encoding="utf-8"))
FPS = 60.0


def run(track_id: str) -> Dict[str, Any]:
    truth = json.loads((TRUTH / f"{track_id}.json").read_text(encoding="utf-8"))
    pictures: list = []
    replay(_load(AUDIO / _file(track_id)), kicks=pictures)
    shown, kick, present = np.array(pictures, dtype=float).T
    real = truth["drums"]["pieces"]["kick"]
    s = grade.event_score(shown[kick > 0.0], [k[0] for k in real], TOL_S, [k[2] in grade.MAY_GRADE for k in real])
    n = int(truth["track"]["duration"] * FPS)
    at = np.clip(np.searchsorted(shown, np.arange(n) / FPS, side="right") - 1, 0, None)
    there = [(r["start"], r["end"]) for r in truth["regions"]["kick_present"] if r["level"] in grade.MAY_GRADE]
    p = grade.state_score(present[at] > 0.0, grade.regions_to_mask(there, n, FPS), FPS)
    number = lambda v: None if np.isnan(v) else round(100 * float(v), 1)
    return {"id": track_id, "song": _file(track_id), "kick": number(s["f1"]), "found": number(s["found"]), "right": number(s["right"]),
            "offset_ms": round(s["offset_ms"], 1), "kick_present": number(p["balanced"])}


def main() -> None:
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    saved = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    for half in (("open", "check") if which == "all" else (which,)):
        with ProcessPoolExecutor(4) as pool:
            rows = list(pool.map(run, SPLIT[half]))
        mean = {k: round(float(np.mean([r[k] for r in rows if r[k] is not None])), 1) for k in ("kick", "found", "right", "kick_present")}
        saved[half] = {"mean": mean, "tracks": rows}
        for r in rows:
            print(half, r)
        print(half, "MEAN", mean)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(saved, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
