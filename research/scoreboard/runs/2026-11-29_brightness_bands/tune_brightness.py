"""Tuning of the brightness rule of BandBrightnessAudioAnalyzer, on the OPEN tracks only (odd ids).

Step 1 (capture): run each open track through the audio front end and keep, per tick, the 32 bands the analyzer
sees on arrival. Tick k is the music at k / 60 s, the same stepping as the scoreboard.
Step 2 (sweep): replay the rule offline over that capture and grade each version against `curves.bright_oct`
(correlation at the best lag within 1 s), averaged over the open tracks.

The even-numbered tracks are never read here: they are the check set.

Run from the repository root:
    research/analyzer_trials/.venv/Scripts/python.exe research/scoreboard/runs/2026-11-29_brightness_bands/tune_brightness.py capture
    research/analyzer_trials/.venv/Scripts/python.exe research/scoreboard/runs/2026-11-29_brightness_bands/tune_brightness.py sweep
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
CAPTURE = REPO / "research" / "scoreboard" / "output" / "tune_brightness"
TRACKS = json.loads((REPO / "research" / "analyzer_trials" / "tracks.json").read_text(encoding="utf-8"))
OPEN_IDS = json.loads((REPO / "research" / "scoreboard" / "split.json").read_text(encoding="utf-8"))["open"]
OPEN = [t for t in TRACKS["tracks"] if t["id"] in OPEN_IDS]
FPS = 60.0


def capture() -> None:
    from music.AudioIngestion import AudioIngestion
    from tools.choreography_probe import HOP, WINDOW, load_audio_mono
    from tools.listener_config import build_listener_infos

    CAPTURE.mkdir(parents=True, exist_ok=True)
    for t in OPEN:
        mono = load_audio_mono(str(REPO / TRACKS["audio_dir"] / t["file"]))
        n = len(mono) // HOP
        front = AudioIngestion(build_listener_infos())
        bands = np.zeros((n, front.nb_multiband), dtype=np.float32)
        chunk = np.zeros(WINDOW, dtype=np.float32)
        for k in range(n):
            s, e = max(0, k * HOP - 2048), min(len(mono), k * HOP + 2048)
            chunk[:] = 0.0
            chunk[: e - s] = mono[s:e]
            front.process_raw_audio(chunk)
            bands[k] = front.multiband_fft_values
        np.savez_compressed(CAPTURE / f"{t['id']}.npz", bands=bands, widths=band_widths(front))
        print(f"[{t['id']}] {n} ticks", flush=True)


def band_widths(front) -> np.ndarray:
    """Number of spectrum bins each band stands for (the sum of its triangle before normalisation)."""
    peak = front.multiband_weight_matrix.max(axis=1)
    return 1.0 / np.maximum(peak, 1e-12)


def centres_hz(n: int = 32) -> np.ndarray:
    from music.BandKickSignals import band_centres_hz

    return band_centres_hz(n)


def load():
    data = []
    for t in OPEN:
        z = np.load(CAPTURE / f"{t['id']}.npz")
        c = np.load(REPO / "research" / "truth" / "tracks" / f"{t['id']}.curves.npz")
        data.append((t["id"], z["bands"].astype(float), z["widths"].astype(float), c["bright_oct"], c["loud_db"] > -50.0))
    return data


def centroid(bands: np.ndarray, widths: np.ndarray, x: np.ndarray, use: np.ndarray, power: float) -> np.ndarray:
    """The rule: centre of the band positions x (octaves), each band weighted by width * value ** power."""
    w = widths[use] * bands[:, use] ** power
    tot = w.sum(axis=1)
    return (w @ x[use]) / np.maximum(tot, 1e-12)


def score(data, x, use, power, smooth: int = 1):
    from research.scoreboard import grade

    out, lags = [], []
    for _, bands, widths, truth, ok in data:
        est = centroid(bands, widths, x, use, power)
        if smooth > 1:
            est = np.convolve(est, np.ones(smooth) / smooth, mode="full")[: len(est)]      # causal
        res = grade.follow_score(est, FPS, truth, 20.0, ok)
        out.append(res["corr"])
        lags.append(res["lag_ms"])
    return float(np.mean(out)), out, float(np.median(lags))


def show(label, res) -> None:
    mean, per, lag = res
    print(f"{label:46s} {100 * mean:5.1f}  lag {lag:4.0f} ms | " + " ".join(f"{100 * v:3.0f}" for v in per))


def fit_positions(data, power: float, use: np.ndarray, free: int, leave_out: str = "") -> np.ndarray:
    """Positions (octaves) of the `free` lowest bands that bring the rule closest to the truth, track by track
    shape only (each track's own mean difference is removed). Alternates a linear least squares on the positions."""
    x = np.log2(centres_hz(len(use)))
    rows, target = [], []
    for tid, bands, widths, truth, ok in data:
        if tid == leave_out:
            continue
        w = widths[use] * bands[:, use] ** power
        share_all = np.zeros((len(bands), len(use)))
        share_all[:, use] = w / np.maximum(w.sum(axis=1, keepdims=True), 1e-12)
        m = min(len(bands) // 3, len(truth))
        share = share_all[: m * 3].reshape(m, 3, -1).mean(axis=1)
        keep = ok[:m] & np.isfinite(truth[:m])
        a = share[keep][:, :free]
        b = truth[:m][keep] - share[keep][:, free:] @ x[free:]
        rows.append(a - a.mean(axis=0))
        target.append(b - b.mean())
    a, b = np.vstack(rows), np.concatenate(target)
    prior = x[:free]
    ridge = 1e-3 * len(b) / 100.0                      # a light pull towards the geometric centres
    sol = np.linalg.solve(a.T @ a + ridge * np.eye(free), a.T @ b + ridge * prior)
    out = x.copy()
    out[:free] = sol
    return out


def sweep() -> None:
    data = load()
    c = centres_hz(32)
    x = np.log2(c)
    print(f"{'rule':46s} mean          | tracks {' '.join(OPEN_IDS)}")
    print("band centres, Hz:", np.round(c).astype(int).tolist())
    for hi in (16000.0, 20000.0):
        use = c <= hi
        for power in (1.0, 1.5, 2.0, 2.5):
            show(f"geometric centres, power {power}, bands <= {hi:.0f}", score(data, x, use, power))
    use = c <= 16000.0
    for smooth in (3, 6, 12):
        show(f"geometric centres, power 2, smoothed {smooth} ticks", score(data, x, use, 2.0, smooth))
    for free in (1, 2, 3, 4, 6, 8):
        for power in (1.5, 2.0, 2.5):
            xf = fit_positions(data, power, use, free)
            show(f"{free} low positions fitted, power {power}", score(data, xf, use, power))
            print("     positions, Hz:", np.round(2.0 ** xf[:free]).astype(int).tolist())
    # honesty test of the fit: positions fitted without a track, scored on that track
    for free in (1, 2, 3, 4):
        per = []
        for i, d in enumerate(data):
            xf = fit_positions(data, 2.0, use, free, leave_out=d[0])
            per.append(score([d], xf, use, 2.0)[0])
        show(f"{free} fitted, each track left out of its own fit", (float(np.mean(per)), per, 0.0))
    v = np.concatenate([centroid(b, w, x, use, 2.0)[::3][: len(ok)][ok[: len(b[::3])]] for _, b, w, _, ok in data])
    print("estimate percentiles 1/5/50/95/99 (oct):", np.round(np.percentile(v, [1, 5, 50, 95, 99]), 2))


if __name__ == "__main__":
    {"capture": capture, "sweep": sweep}[sys.argv[1]]()
