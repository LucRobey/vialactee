"""Try ways of computing `fullness` from the 32 bands, on the OPEN tracks only, scored with the grader's own function.

The truth (research/truth/measures.py `fullness`): 8 octaves from 40 Hz to 16 kHz, each level smoothed over 0.5 s;
an octave is active when within 15 dB of its 90th percentile over the whole song; the value is the share active.
Live, the song is not over: the question here is how to estimate that loud level from what has been heard.
The band values of every tick are kept under research/scoreboard/output/tune_fullness/ (not committed).

    research/analyzer_trials/.venv/Scripts/python.exe research/scoreboard/runs/2026-11-30_fullness_bands/tune_fullness.py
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
from research.truth.measures import FULLNESS_BANDS               # noqa: E402
from tools.choreography_probe import HOP, load_audio_mono        # noqa: E402
from tools.listener_config import build_listener_infos           # noqa: E402

TRACKS = json.loads((REPO / "research" / "analyzer_trials" / "tracks.json").read_text(encoding="utf-8"))
OPEN_IDS = json.loads((REPO / "research" / "scoreboard" / "split.json").read_text(encoding="utf-8"))["open"]
OUT = REPO / "research" / "scoreboard" / "output" / "tune_fullness"

ING = AudioIngestion(build_listener_infos())
MATRIX = ING.multiband_weight_matrix
BINS = 1.0 / MATRIX.max(axis=1)
TO_MS = 2.0 / (ING.buffer_size * float(np.sum(ING.hanning_window ** 2)) * (150.0 / (ING.buffer_size / 1024.0)) ** 2)
FREQS = np.fft.rfftfreq(ING.buffer_size, 1.0 / ING.sample_rate)
# share of each band's weight that falls in each octave of the truth (octaves x bands)
SHARE = np.stack([MATRIX[:, (FREQS >= lo) & (FREQS < hi)].sum(axis=1) for lo, hi in zip(FULLNESS_BANDS[:-1], FULLNESS_BANDS[1:])])
FPS, LOOK, SMOOTH = 60, 300, 30


def bands_of(track: dict) -> np.ndarray:
    path = OUT / f"{track['id']}.npy"
    if path.exists():
        return np.load(path)
    OUT.mkdir(parents=True, exist_ok=True)
    mono = load_audio_mono(str(REPO / TRACKS["audio_dir"] / track["file"]))
    n = len(mono) // HOP
    out = np.zeros((n, len(BINS)))
    padded = np.concatenate([np.zeros(2048, np.float32), mono, np.zeros(4096, np.float32)])
    for k in range(n):
        ING.process_raw_audio(padded[k * HOP: k * HOP + 4096])      # window centred on tick k, as in the replay
        out[k] = ING.multiband_fft_values
    np.save(path, out)
    return out


def octave_db(bands: np.ndarray) -> np.ndarray:
    """Level of each octave on each tick, in dB (ticks x octaves)."""
    power = (bands ** 2 * BINS * TO_MS) @ SHARE.T
    return 10.0 * np.log10(power + 1e-12)


def smoothed(db: np.ndarray, n: int = SMOOTH) -> np.ndarray:
    """Centred moving average over n ticks (the delay line has the 0.25 s of future it needs)."""
    kern = np.ones(n)
    den = np.convolve(np.ones(len(db)), kern, mode="same")
    return np.stack([np.convolve(c, kern, mode="same") / den for c in db.T], axis=1)


def seen(k: int, n: int) -> int:
    """The last tick that has arrived when tick k reaches the speakers."""
    return min(n - 1, k + LOOK)


def ref_whole(s: np.ndarray, audible: np.ndarray, q: float) -> np.ndarray:
    """What the truth does: the percentile over the whole song. Not possible live; the ceiling of this front end."""
    return np.tile(np.percentile(s, q, axis=0), (len(s), 1))


def ref_peak(s: np.ndarray, audible: np.ndarray, fall_db_s: float) -> np.ndarray:
    """Peak follower: jumps up to a louder value, comes down slowly. Silence does not move it."""
    r = np.full(s.shape[1], -200.0)
    at = np.empty_like(s)
    for i in range(len(s)):
        if audible[i]:
            r = np.maximum(s[i], r - fall_db_s / FPS)
        at[i] = r
    return at[[seen(k, len(s)) for k in range(len(s))]]


def ref_hist(s: np.ndarray, audible: np.ndarray, q: float, half_life_s: float) -> np.ndarray:
    """Percentile of a histogram of everything heard (1 dB cells), old values fading with the half-life."""
    lo, cells = -100.0, 110
    hist = np.zeros((s.shape[1], cells))
    idx = np.clip((s - lo).astype(int), 0, cells - 1)
    keep = 0.5 ** (1.0 / (half_life_s * FPS)) if half_life_s > 0 else 1.0
    rows = np.arange(s.shape[1])
    at = np.full(s.shape, -200.0)
    for i in range(len(s)):
        if audible[i]:
            hist *= keep
            hist[rows, idx[i]] += 1.0
        c = np.cumsum(hist, axis=1)
        if c[0, -1] > 0:
            at[i] = lo + np.argmax(c >= c[:, -1:] * q / 100.0, axis=1) + 0.5
    return at[[seen(k, len(s)) for k in range(len(s))]]


def fullness_of(s: np.ndarray, ref: np.ndarray, audible: np.ndarray, drop: float, ramp: float = 0.0,
                floor: float = -75.0) -> np.ndarray:
    margin = s - (ref - drop)
    active = np.clip(0.5 + margin / ramp, 0.0, 1.0) if ramp > 0 else (margin >= 0).astype(float)
    active[s < floor] = 0.0
    return active.mean(axis=1) * audible


def load(ids=OPEN_IDS) -> list:
    data = []
    for t in TRACKS["tracks"]:
        if t["id"] not in ids:
            continue
        with np.load(REPO / "research" / "truth" / "tracks" / f"{t['id']}.curves.npz") as z:
            truth, loud = z["fullness"], z["loud_db"]
        bands = bands_of(t)
        total = 10.0 * np.log10((bands ** 2) @ BINS * TO_MS + 1e-12)
        data.append((t["id"], smoothed(octave_db(bands)), total > -53.0, truth, loud))
    return data


def score(data: list, values: list) -> np.ndarray:
    rows = [grade.follow_score(v, 60.0, truth, 20.0, loud > -50.0) for v, (_, _, _, truth, loud) in zip(values, data)]
    return np.array([[100 * r["corr"], r["lag_ms"]] for r in rows])


def main() -> None:
    data = load()

    def report(name: str, ref_fn, drop: float, ramp: float = 0.0, floor: float = -75.0, refs=None) -> None:
        refs = refs or [ref_fn(s, a) for _, s, a, _, _ in data]
        vals = [fullness_of(s, r, a, drop, ramp, floor) for (_, s, a, _, _), r in zip(data, refs)]
        sc = score(data, vals)
        err = np.mean([np.mean(np.abs(v[::3][:len(t)] - t[:len(v[::3])])[l[:len(v[::3])] > -50])
                       for v, (_, _, _, t, l) in zip(vals, data)])
        print(f"{name} | drop {drop} ramp {ramp} floor {floor} | {sc[:, 0].mean():.2f} | min {sc[:, 0].min():.0f} | err {err:.3f} | "
              + " ".join(f"{x:.0f}" for x in sc[:, 0]) + f" | lag {sc[:, 1].min():.0f}..{sc[:, 1].max():.0f}", flush=True)

    print("way | settings | mean | worst | mean gap to truth (0..1) | " + " ".join(d[0] for d in data))
    refs = [ref_whole(s, a, 90) for _, s, a, _, _ in data]
    for drop in (12, 15, 18):
        for ramp in (0, 6, 12):
            report("whole song (ceiling)", None, drop, ramp, refs=refs)
    for fall in (0.1, 0.3, 1.0):
        refs = [ref_peak(s, a, fall) for _, s, a, _, _ in data]
        for drop in (15, 18, 21, 24):
            for ramp in (0, 12):
                report(f"peak, falls {fall} dB/s", None, drop, ramp, refs=refs)
    for q in (80, 90, 97):
        for half in (0, 120, 30):
            refs = [ref_hist(s, a, q, half) for _, s, a, _, _ in data]
            for drop in (12, 15, 18, 21):
                for ramp in (0, 12):
                    report(f"percentile {q}, half-life {half} s", None, drop, ramp, refs=refs)


if __name__ == "__main__":
    main()
