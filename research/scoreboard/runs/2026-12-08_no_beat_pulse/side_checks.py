"""Side checks of run 2026-12-08_no_beat_pulse, on the OPEN tracks only.

false: share of the music time where `no_beat` is on, on the open tracks whose truth has no no-beat stretch
       (the scoreboard does not grade them), production against the candidate, from the grade's recordings.
volume: the candidate's `no_beat` on three open tracks played at half and at double level, against normal level
       (share of the time the answer changes, and the balanced score where the track is graded).

    research/analyzer_trials/.venv/Scripts/python.exe research/scoreboard/runs/2026-12-08_no_beat_pulse/side_checks.py false
    research/analyzer_trials/.venv/Scripts/python.exe research/scoreboard/runs/2026-12-08_no_beat_pulse/side_checks.py volume
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
OUT = REPO / "research" / "scoreboard" / "output"
TRACKS = json.loads((REPO / "research" / "analyzer_trials" / "tracks.json").read_text(encoding="utf-8"))
SPLIT = json.loads((REPO / "research" / "scoreboard" / "split.json").read_text(encoding="utf-8"))
OPEN = [t for t in TRACKS["tracks"] if t["id"] in SPLIT["open"]]
FPS = 60.0


def truth_masks(tid: str, n: int):
    from research.scoreboard import grade
    tr = json.loads((REPO / "research" / "truth" / "tracks" / f"{tid}.json").read_text(encoding="utf-8"))
    nb = grade.regions_to_mask([(r["start"], r["end"]) for r in tr["regions"].get("no_beat", [])], n, FPS)
    si = grade.regions_to_mask([(r["start"], r["end"]) for r in tr["regions"].get("silence", [])], n, FPS)
    return nb, si


def false_on() -> None:
    for t in OPEN:
        row = []
        for model in ("MultiBandOnsetAudioAnalyzer", "AttackNoBeatAudioAnalyzer"):
            with np.load(OUT / model / f"{t['id']}.npz", allow_pickle=True) as z:
                v = z["no_beat"]
            est = np.array([bool(x) if x is not None else False for x in v])
            nb, si = truth_masks(t["id"], len(est))
            music = ~si & ~nb
            row.append(100 * float(np.mean(est[music])))
        print(f"{t['id']} {t['file'][:28]:28s} 'no beat' said while the truth has a beat: production {row[0]:4.1f}%  candidate {row[1]:4.1f}%")


def _play(args):
    tid, gain = args
    from research.scoreboard.record import record_track
    from research.experiments.models.AttackNoBeatAudioAnalyzer import AttackNoBeatAudioAnalyzer
    from tools.choreography_probe import load_audio_mono
    t = [x for x in TRACKS["tracks"] if x["id"] == tid][0]
    mono = load_audio_mono(str(REPO / TRACKS["audio_dir"] / t["file"])) * gain
    rec = record_track(mono, AttackNoBeatAudioAnalyzer)
    return tid, gain, np.array([bool(x) if x is not None else False for x in rec["no_beat"]])


def volume() -> None:
    from research.scoreboard import grade
    jobs = [(tid, g) for tid in ("03", "11", "19") for g in (0.5, 1.0, 2.0)]
    with ProcessPoolExecutor(max_workers=5) as pool:
        res = list(pool.map(_play, jobs))
    by = {(tid, g): est for tid, g, est in res}
    for tid in ("03", "11", "19"):
        ref = by[(tid, 1.0)]
        nb, si = truth_masks(tid, len(ref))
        for g in (0.5, 1.0, 2.0):
            est = by[(tid, g)]
            n = min(len(est), len(ref))
            changed = 100 * float(np.mean(est[:n] != ref[:n]))
            score = grade.state_score(est, nb, FPS)["balanced"] if nb.any() else float("nan")
            print(f"{tid} level x{g}: answer differs from normal level {changed:4.1f}% of the time, score {100 * score:5.1f}")


if __name__ == "__main__":
    {"false": false_on, "volume": volume}[sys.argv[1]]()
