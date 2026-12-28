"""Risers: the sound keeps climbing for seconds. Heard on the music without the voice and above the bass, by four measurements.

The first rule (`measures.riser_regions`) looked at the brightness of the whole mix, which also climbs when the bass stops or a singer
opens a vowel. Here the voice is taken out by two separation models (Demucs, Open-Unmix), and on each the middle of the spectrum above
LOW_HZ is measured twice: weighted by power, and by amplitude (scaled: amplitudes move less). A climb is a rise of RISE_OCT over WINDOW_S
that a straight line explains to STEADY of its variance, so a jump is not a climb.

- all four see it: level M2, may grade;
- one sees it, or two see half of it: level W, never grades, and an answer there is neither right nor wrong.

    python -m research.truth.risers          measure again and rewrite the lane `regions.riser` of the 20 track files (needs the stems)
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

from research.truth import measures

LOW_HZ: float = 300.0
WINDOW_S: float = 4.0
RISE_OCT: float = 0.7
STEADY: float = 0.75
HALF_RISE_OCT, HALF_STEADY = 0.35, 0.6
AMPLITUDE_SCALE: float = 0.6
QUIET_DB: float = -45.0
MODELS: Tuple[str, str] = ("stems", "stems_umx")


def centres(path: Path) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Middle of the spectrum above LOW_HZ without the voice, in octaves, by power and by amplitude; and the level in dB."""
    y = 0
    for family in ("drums", "bass", "other"):
        part, sr = measures.load_mono(str(path / f"{family}.wav"))
        y = y + part
    power, freqs = measures.spectra(y, sr)
    band = (freqs >= LOW_HZ) & (freqs <= 16000.0)
    amplitude, octave = np.sqrt(power[:, band]), np.log2(freqs[band])
    return (measures.centroid_oct(power, freqs, LOW_HZ), (amplitude * octave).sum(1) / (amplitude.sum(1) + 1e-9),
            10.0 * np.log10(power[:, band].sum(1) + 1e-12))


def climb(x: np.ndarray, window_s: float = WINDOW_S) -> Tuple[np.ndarray, np.ndarray]:
    """For the window that starts at each point: the rise of its best straight line, and the share of the variance it explains."""
    b = measures.smooth(x, 1.0)
    w, n = int(window_s * measures.CURVE_HZ), len(b)
    rise, steady = np.zeros(n), np.zeros(n)
    if n < w or not np.isfinite(b).any():
        return rise, steady
    b = np.nan_to_num(b, nan=float(np.nanmedian(b)))
    t = np.arange(w) - (w - 1) / 2.0
    v = np.lib.stride_tricks.sliding_window_view(b, w)
    slope = (v * t).sum(1) / (t ** 2).sum()
    spread = ((v - v.mean(1)[:, None]) ** 2).sum(1)
    rise[: n - w + 1], steady[: n - w + 1] = slope * w, slope ** 2 * (t ** 2).sum() / (spread + 1e-9)
    return rise, steady


def risers(measured: List[Tuple[np.ndarray, np.ndarray, np.ndarray]]) -> List[Dict]:
    """The lane, from the `centres` of each model."""
    n = min(len(m[0]) for m in measured)
    full, half = [], []
    for power, amplitude, _ in measured:
        for x, scale in ((power, 1.0), (amplitude, AMPLITUDE_SCALE)):
            rise, steady = climb(x)
            full.append(((rise > RISE_OCT * scale) & (steady > STEADY))[:n])
            half.append(((rise > HALF_RISE_OCT * scale) & (steady > HALF_STEADY))[:n])
    loud = np.minimum.reduce([m[2][:n] for m in measured]) > QUIET_DB
    sure = np.logical_and.reduce(full) & loud
    maybe = np.logical_or.reduce(full) | (np.sum(half, axis=0) >= 2)
    w = int(WINDOW_S * measures.CURVE_HZ)
    spread = lambda m: np.convolve(m.astype(float), np.ones(w))[:n] > 0.5           # a window counts from its start to its end
    sure, maybe = spread(sure), spread(maybe)
    lane = [{"start": a, "end": b, "level": "M2", "source": "four measurements climb"} for a, b in measures.regions(sure)]
    lane += [{"start": a, "end": b, "level": "W", "source": "some measurements climb"} for a, b in measures.regions(maybe & ~sure)]
    return sorted(lane, key=lambda r: r["start"])


def of_track(out: Path, tid: str) -> List[Dict]:
    return risers([centres(out / model / tid) for model in MODELS])


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    for path in sorted((root / "truth" / "tracks").glob("[0-9][0-9].json")):
        truth = json.loads(path.read_text(encoding="utf-8"))
        truth["regions"]["riser"] = of_track(root / "analyzer_trials" / "output", path.stem)
        path.write_text(json.dumps(truth, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(path.stem, sum(r["level"] == "M2" for r in truth["regions"]["riser"]), "sure", flush=True)


if __name__ == "__main__":
    main()
