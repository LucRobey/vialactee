"""The owner's songs played one after another, whole, through the live ear: one continuous sound, tick by tick.
Writes output/style_songs/playlist_<seed>.npz: p (answers x 400, one every 2.05 s), loud (mean of each 16 ms row), songs, ends (s).
PY research/analyzer_trials/style_playlist.py <folder> <seed>"""
import re, sys
from pathlib import Path
import numpy as np
from common import load_audio
from live_style import EVERY, PATCH, RATE, STEP_S, TICK, LiveEar
from run_style import OUT, session


def main():
    F = sorted(p for p in Path(sys.argv[1]).rglob("*") if p.suffix.lower() in (".mp3", ".wav", ".flac", ".ogg") and (OUT / f"{p.stem}.npz").exists() and not p.stem.endswith("_1"))
    F = [F[i] for i in np.random.default_rng(int(sys.argv[2])).permutation(len(F))]
    ear, tail, P, loud, ends, k, due = LiveEar(session()), np.zeros(4096), [], [], [], 0, STEP_S
    for f in F:
        y = np.concatenate([tail, np.asarray(load_audio(str(f), sr=RATE, mono=True)[0]).reshape(-1)])
        n = (len(y) - 4096) // TICK
        for i in range(1, n + 1):
            k += 1; before = ear.n; ear.listen(y[i * TICK:i * TICK + 4096])
            loud += [ear.rows[j % PATCH].mean() for j in range(before, ear.n)]
            if k * TICK / RATE >= due and ear.n >= PATCH:
                P.append(ear.answer()); due += STEP_S
        tail = y[n * TICK:n * TICK + 4096]; ends.append(k * TICK / RATE)
    np.savez(OUT.parent / "style_songs" / f"playlist_{sys.argv[2]}.npz", p=np.array(P), loud=np.array(loud, np.float32), songs=[f.stem for f in F], ends=ends)
    print(len(F), "songs", round(ends[-1] / 3600, 1), "h", len(P), "answers")


if __name__ == "__main__":
    main()
