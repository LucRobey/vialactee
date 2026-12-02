"""Tool: Open-Unmix (umxhq, drums only) source separation -> output/stems_umx/<id>/drums.wav

A second separation model, from another team and of another design than Demucs (run_demucs.py), so that a drum
measurement (the kick level, `curves.kick_db`) can be checked by two tools. Added 2026-12-01 with the owner's approval
(package openunmix 1.3.0 from PyPI, weights drums-9619578f.pth, 35.6 MB, from Zenodo record 3370489, http://doi.org/10.5281/zenodo.3370489).

Usage: python run_openunmix.py [track ids...]   (default: all 20)
CPU-only. torchaudio is never loaded: this machine's application control policy blocks its native library, and
Open-Unmix needs it only for file input / output, which libsndfile does here. A placeholder module stands in for it.
"""
from __future__ import annotations

import sys
import time
import types

import numpy as np
import soundfile as sf
import torch

from common import OUT, load_audio, load_tracks, parse_only

SR = 44100
CHUNK_S = 30.0          # separate in pieces of this length (memory), with OVERLAP_S on each side
OVERLAP_S = 2.0


def _model():
    sys.modules.setdefault("torchaudio", types.ModuleType("torchaudio"))     # placeholder, see the docstring
    import openunmix

    sep = openunmix.umxhq(targets=["drums"], device="cpu", niter=1, residual=True)     # drums + "the rest" (Wiener needs 2)
    sep.eval()
    return sep


def separate(sep, y: np.ndarray) -> np.ndarray:
    """y: (2, n) at 44.1 kHz -> drums (2, n), in overlapping chunks, each kept only in its middle part."""
    n = y.shape[1]
    out = np.zeros_like(y)
    step, pad = int(CHUNK_S * SR), int(OVERLAP_S * SR)
    for a in range(0, n, step):
        lo, hi = max(0, a - pad), min(n, a + step + pad)
        with torch.no_grad():
            est = sep(torch.from_numpy(y[:, lo:hi])[None])[0, 0].numpy()        # (sample, target, channel, time)
        b = min(n, a + step)
        out[:, a:b] = est[:, a - lo:b - lo]
    return out


def main() -> None:
    torch.set_num_threads(max(1, torch.get_num_threads()))
    sep = _model()
    for t in load_tracks(parse_only(sys.argv[1:])):
        dest = OUT / "stems_umx" / t["id"]
        if (dest / "drums.wav").exists():
            print(f"[{t['id']}] drums exist, skipping")
            continue
        t0 = time.time()
        y, _ = load_audio(t["path"], sr=SR)
        if y.shape[0] == 1:
            y = np.repeat(y, 2, axis=0)
        drums = separate(sep, y.astype(np.float32))
        dest.mkdir(parents=True, exist_ok=True)
        sf.write(dest / "drums.wav", drums.T, SR, subtype="PCM_16")
        print(f"[{t['id']}] {t['file'][:40]:40s} {y.shape[1] / SR:6.1f}s audio -> {time.time() - t0:6.1f}s", flush=True)


if __name__ == "__main__":
    main()
