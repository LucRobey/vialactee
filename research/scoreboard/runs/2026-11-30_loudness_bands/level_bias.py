"""How far is "power of the 32 bands, in dB" from the true level of the mix? Measured on the OPEN tracks only, on
the same 4096-sample windows as the truth (20 a second), with the formula of the candidate. Also a sine and noise.

    research/analyzer_trials/.venv/Scripts/python.exe research/scoreboard/runs/2026-11-30_loudness_bands/level_bias.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))

from music.AudioIngestion import AudioIngestion            # noqa: E402
from tools.choreography_probe import load_audio_mono       # noqa: E402
from tools.listener_config import build_listener_infos     # noqa: E402

TRACKS = json.loads((REPO / "research" / "analyzer_trials" / "tracks.json").read_text(encoding="utf-8"))
OPEN_IDS = json.loads((REPO / "research" / "scoreboard" / "split.json").read_text(encoding="utf-8"))["open"]

ING = AudioIngestion(build_listener_infos())
MATRIX = ING.multiband_weight_matrix
BINS = 1.0 / MATRIX.max(axis=1)
SCALE = 150.0 / (ING.buffer_size / 1024.0)
TO_MS = 2.0 / (ING.buffer_size * float(np.sum(ING.hanning_window ** 2)) * SCALE ** 2)


def band_estimate_db(chunk: np.ndarray) -> float:
    ING.process_raw_audio(chunk)
    return 10.0 * np.log10(float(np.dot(ING.multiband_fft_values ** 2, BINS)) * TO_MS + 1e-12)


def exact_db(chunk: np.ndarray) -> float:
    p = np.abs(np.fft.rfft(chunk * ING.hanning_window)) ** 2
    return 10.0 * np.log10(float(p.sum()) * 2.0 / (ING.buffer_size * float(np.sum(ING.hanning_window ** 2))) + 1e-12)


def main() -> None:
    t = np.arange(4096) / 44100
    for name, x in [(f"sine {hz} Hz", 0.5 * np.sin(2 * np.pi * hz * t)) for hz in (60, 200, 1000, 5000)] + \
                   [("white noise", np.random.default_rng(0).normal(0, 0.1, 4096))]:
        print(f"{name:12s} true {exact_db(x):6.1f} dB, bands {band_estimate_db(x):6.1f} dB")
    diffs, ests, per = [], [], []
    for tr in TRACKS["tracks"]:
        if tr["id"] not in OPEN_IDS:
            continue
        mono = load_audio_mono(str(REPO / TRACKS["audio_dir"] / tr["file"]))
        e, x = [], []
        for c in range(2048, len(mono) - 2048, 2205):
            chunk = mono[c - 2048: c + 2048]
            e.append(band_estimate_db(chunk))
            x.append(exact_db(chunk))
        e, x = np.array(e), np.array(x)
        k = x > -50.0
        d = e[k] - x[k]
        diffs.append(d)
        ests.append(e[k])
        per.append(f"{tr['id']}: bands minus true, median {np.median(d):+.1f} dB, 5% to 95% {np.percentile(d, 5):+.1f} to "
                   f"{np.percentile(d, 95):+.1f}, correlation {np.corrcoef(e[k], x[k])[0, 1]:.3f}")
    print("\n".join(per))
    d, e = np.concatenate(diffs), np.concatenate(ests)
    print(f"all open tracks: median {np.median(d):+.2f} dB, 5% to 95% {np.percentile(d, 5):+.2f} to {np.percentile(d, 95):+.2f}")
    print("band estimate while audible, percentiles 1 5 50 95 99 100:", np.round(np.percentile(e, [1, 5, 50, 95, 99, 100]), 1))


if __name__ == "__main__":
    main()
