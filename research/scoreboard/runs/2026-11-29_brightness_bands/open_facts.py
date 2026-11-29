"""Facts for the proposal, measured on the OPEN tracks only (needs a `cycle grade` of the candidate first).

1. The candidate's recorded value against the truth, in octaves: how far off, and whether songs rank the same.
2. A check of the grading itself: the truth's own measure, computed 60 times a second straight from the audio and
   placed at its exact time, graded by `grade.follow_score` as it is, then read one tick later.

Run from the repository root:
    research/analyzer_trials/.venv/Scripts/python.exe research/scoreboard/runs/2026-11-29_brightness_bands/open_facts.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))

from research.scoreboard import grade                     # noqa: E402
from research.truth import measures                       # noqa: E402
from tools.choreography_probe import HOP, load_audio_mono  # noqa: E402

TRACKS = json.loads((REPO / "research" / "analyzer_trials" / "tracks.json").read_text(encoding="utf-8"))
OPEN_IDS = json.loads((REPO / "research" / "scoreboard" / "split.json").read_text(encoding="utf-8"))["open"]
OUT = REPO / "research" / "scoreboard" / "output" / "BandBrightnessAudioAnalyzer"
LOW, SPAN = np.log2(100.0), np.log2(32.0)


def one_tick_later(x: np.ndarray) -> np.ndarray:
    return np.concatenate([x[:1], x[:-1]])


def exact_centroid(mono: np.ndarray, n: int) -> np.ndarray:
    """The truth's centroid on a window centred on every tick k / 60 s."""
    yp = np.concatenate([np.zeros(2048, np.float32), mono, np.zeros(4096, np.float32)])
    win = np.hanning(4096).astype(np.float32)
    freqs = np.fft.rfftfreq(4096, 1.0 / 44100)
    out = np.empty(n)
    for a in range(0, n, 512):
        idx = np.arange(a, min(n, a + 512))[:, None] * HOP + np.arange(4096)[None, :]
        power = np.abs(np.fft.rfft(yp[idx] * win, axis=1)) ** 2 * 2.0 / (4096 * float(np.sum(win ** 2)))
        out[a:a + len(idx)] = measures.centroid_oct(power, freqs)
    return out


def main() -> None:
    err, bias, med_c, med_t, rows = [], [], [], [], []
    perfect, perfect_late, cand, cand_late, slow = [], [], [], [], []
    for t in TRACKS["tracks"]:
        if t["id"] not in OPEN_IDS:
            continue
        z = np.load(REPO / "research" / "truth" / "tracks" / f"{t['id']}.curves.npz")
        truth, ok = z["bright_oct"], z["loud_db"] > -50.0
        value = np.load(OUT / f"{t['id']}.npz")["brightness"].astype(float)
        m = min(len(value) // 3, len(truth))
        est = value[: 3 * m: 3]                     # tick 3 i is the instant i / 20 s
        keep = ok[:m] & np.isfinite(truth[:m])
        have = keep & np.isfinite(est)
        diff = LOW + SPAN * est[have] - truth[:m][have]
        clipped = (est[have] <= 0.0) | (est[have] >= 1.0)
        rows.append(f"{t['id']}: typically {np.median(np.abs(diff)):.2f} oct off (bias {np.median(diff):+.2f}); "
                    f"empty while audible {100 * np.mean(~np.isfinite(est[keep])):.2f}%; at 0 or 1 {100 * np.mean(clipped):.1f}%")
        err.append(np.abs(diff)); bias.append(diff)
        med_c.append(float(np.median(LOW + SPAN * est[have]))); med_t.append(float(np.median(truth[:m][have])))
        mono = load_audio_mono(str(REPO / TRACKS["audio_dir"] / t["file"]))
        exact = exact_centroid(mono, len(value))
        for x, into in ((exact, perfect), (one_tick_later(exact), perfect_late), (value, cand), (one_tick_later(value), cand_late)):
            into.append(grade.follow_score(x, 60.0, truth, 20.0, ok)["corr"])
        # both curves smoothed over 1 s: does the slow movement follow?
        full = np.where(have, LOW + SPAN * est, np.nan)
        a, b = measures.smooth(full, 1.0), measures.smooth(np.where(keep, truth[:m], np.nan), 1.0)
        s = keep & np.isfinite(a) & np.isfinite(b)
        slow.append(float(np.corrcoef(a[s], b[s])[0, 1]))
    print("\n".join(rows))
    print(f"all open tracks: typically {np.median(np.concatenate(err)):.2f} octave off, bias {np.median(np.concatenate(bias)):+.2f}")
    order = np.corrcoef(np.argsort(np.argsort(med_c)), np.argsort(np.argsort(med_t)))[0, 1]
    print(f"ranking of the 10 songs from darkest to brightest, candidate against truth: rank correlation {order:.2f}")
    print("  middle value per song, candidate (oct):", np.round(med_c, 2).tolist())
    print("  middle value per song, truth     (oct):", np.round(med_t, 2).tolist())
    print(f"slow movement (both smoothed over 1 s): {100 * np.mean(slow):.1f}")
    print(f"grading check, truth's own measure at its exact time: {100 * np.mean(perfect):.1f}; read one tick (17 ms) later: {100 * np.mean(perfect_late):.1f}")
    print(f"grading check, candidate: {100 * np.mean(cand):.1f}; read one tick later: {100 * np.mean(cand_late):.1f}")


if __name__ == "__main__":
    main()
