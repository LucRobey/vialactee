"""Try ways of turning the 32 bands into one level, on the OPEN tracks only, scored with the grader's own function.

The bands of the front end are MEAN magnitudes, so the power of a band is value^2 x bins^p: p = 1 is right for
noise (spread over the whole band), p = 2 for one pure tone in the band. Each way is a level in dB, scored by
`grade.follow_score` as the scoreboard does (only while the music is audible). The band values of every tick are
kept under research/scoreboard/output/tune_loudness/ (not committed).

    research/analyzer_trials/.venv/Scripts/python.exe research/scoreboard/runs/2026-11-30_loudness_bands/tune_loudness.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))

from music.AudioIngestion import AudioIngestion                  # noqa: E402
from research.scoreboard import grade                            # noqa: E402
from tools.choreography_probe import HOP, load_audio_mono        # noqa: E402
from tools.listener_config import build_listener_infos           # noqa: E402

TRACKS = json.loads((REPO / "research" / "analyzer_trials" / "tracks.json").read_text(encoding="utf-8"))
OPEN_IDS = json.loads((REPO / "research" / "scoreboard" / "split.json").read_text(encoding="utf-8"))["open"]
OUT = REPO / "research" / "scoreboard" / "output" / "tune_loudness"

ING = AudioIngestion(build_listener_infos())
BINS = 1.0 / ING.multiband_weight_matrix.max(axis=1)
TO_MS = 2.0 / (ING.buffer_size * float(np.sum(ING.hanning_window ** 2)) * (150.0 / (ING.buffer_size / 1024.0)) ** 2)


def bands_of(track: dict) -> np.ndarray:
    path = OUT / f"{track['id']}.npy"
    if path.exists():
        return np.load(path)
    mono = load_audio_mono(str(REPO / TRACKS["audio_dir"] / track["file"]))
    n = len(mono) // HOP
    out = np.zeros((n, len(BINS)))
    padded = np.concatenate([np.zeros(2048, np.float32), mono, np.zeros(4096, np.float32)])
    for k in range(n):
        ING.process_raw_audio(padded[k * HOP: k * HOP + 4096])      # window centred on tick k, as in the replay
        out[k] = ING.multiband_fft_values
    np.save(path, out)
    return out


def main() -> None:
    data = []
    for t in TRACKS["tracks"]:
        if t["id"] in OPEN_IDS:
            truth = np.load(REPO / "research" / "truth" / "tracks" / f"{t['id']}.curves.npz")["loud_db"]
            data.append((t["id"], bands_of(t), truth))

    def score(level_of) -> list:
        return [grade.follow_score(level_of(b), 60.0, truth, 20.0, truth > -50.0)["corr"] for _, b, truth in data]

    ways = {}
    for p in (0.0, 0.5, 1.0, 1.25, 1.5, 1.75, 2.0):
        w = BINS ** p
        ways[f"dB, bins^{p}"] = lambda b, w=w: 10 * np.log10(np.maximum((b ** 2) @ w, 1e-12))
    ways["plain sum of magnitudes, dB"] = lambda b: 20 * np.log10(np.maximum(b @ BINS, 1e-6))
    ways["bins^1, not in dB (power)"] = lambda b: (b ** 2) @ BINS
    ways["bins^1, square root"] = lambda b: np.sqrt((b ** 2) @ BINS)
    print("way | mean | " + " ".join(i for i, _, _ in data))
    for name, fn in ways.items():
        s = score(fn)
        print(f"{name} | {100 * np.mean(s):.2f} | " + " ".join(f"{100 * x:.0f}" for x in s))

    # the fixed 0..1 scale: how much does clipping cost, and what share of the audible time sits at an end?
    print("\nscale (bins^p, low dB to high dB) | mean | at 0 % | at 1 %")
    for p in (1.0, 1.5):
        offset = np.median(np.concatenate([10 * np.log10(np.maximum((b ** 2) @ (BINS ** p), 1e-12) * TO_MS)[::3][:len(t)]
                                           [t[:len(b[::3])] > -50] - t[:len(b[::3])][t[:len(b[::3])] > -50] for _, b, t in data]))
        print(f"p={p}: median (band level - true level) = {offset:+.2f} dB")
        for low, high in ((-40, -5), (-50, -5), (-60, 0)):
            def fn(b, p=p, low=low, high=high, offset=offset):
                db = 10 * np.log10(np.maximum((b ** 2) @ (BINS ** p) * TO_MS, 1e-12)) - offset
                return np.clip((db - low) / (high - low), 0, 1)
            s = score(fn)
            at0 = at1 = tot = 0
            for _, b, t in data:
                v = fn(b)[::3][:len(t)]
                k = t[:len(v)] > -50
                at0 += np.sum(v[k] <= 0); at1 += np.sum(v[k] >= 1); tot += k.sum()
            print(f"p={p}, {low} to {high} | {100 * np.mean(s):.2f} | {100 * at0 / tot:.2f} | {100 * at1 / tot:.2f}")


if __name__ == "__main__":
    main()
