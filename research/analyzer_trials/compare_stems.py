"""Do two separation tools say the same about each family (Demucs in output/stems, Open-Unmix in output/stems_umx)?

Per song and family, over the audible time, 20 values a second, with the measures of research/truth/measures.py:

    playing   share of the time both say on or both say off; `balanced` = mean of (B on while A on, B off while A off), 0.5 = chance
    level     share of the time the two levels agree within 6 dB after their usual gap (kick_agreement), and their correlation there

Prints a table and writes output/compare_stems.json. Changes no truth file.
Run from the repository root: research/analyzer_trials/.venv/Scripts/python.exe research/analyzer_trials/compare_stems.py [track ids...]
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from research.truth import measures as M  # noqa: E402

OUT = Path(__file__).resolve().parent / "output"
STEMS = ("drums", "bass", "vocals", "other")


def one(tid: str) -> dict:
    c = np.load(REPO / "research" / "truth" / "tracks" / f"{tid}.curves.npz")
    mix = c["loud_db"]
    n, ok = len(mix), mix > M.SILENCE_DB
    res, la, lb = {"id": tid}, np.zeros(n), np.zeros(n)
    for s in STEMS:
        y, sr = M.load_mono(str(OUT / "stems_umx" / tid / f"{s}.wav"))
        p, f = M.spectra(y, sr)
        p = p[:n] if p.shape[0] >= n else np.pad(p, ((0, n - p.shape[0]), (0, 0)))
        a, b = c[f"stem_{s}_db"], M.band_db(p, f, 0.0, sr)
        pa, pb = (M.stem_presence(x, mix, M.STEM_REL_DB.get(s, 18.0)) for x in (a, b))
        la, lb = la + pa, lb + pb
        m = np.zeros((2, n), dtype=bool)                    # as the truth writes them: stretches, short gaps bridged
        for k, x in enumerate((pa, pb)):
            for u, v in M.regions(x, min_s=M.STEM_MIN_S, bridge_s=M.STEM_BRIDGE_S):
                m[k, int(round(u * M.CURVE_HZ)):int(round(v * M.CURVE_HZ))] = True
        A, B = m[0][ok], m[1][ok]
        parts = [float(x) for x in ([B[A].mean()] if A.any() else []) + ([(~B[~A]).mean()] if (~A).any() else [])]
        agree, gap = M.kick_agreement(a, b, mix)
        g = agree > 0.5
        res[s] = {"on_a": float(A.mean()), "on_b": float(B.mean()), "same": float((A == B).mean()),
                  "balanced": float(np.mean(parts)) if len(parts) == 2 else None, "level_agree": float(agree[ok].mean()), "gap_db": gap,
                  "corr_all": float(np.corrcoef(a[ok], b[ok])[0, 1]), "corr_agreed": float(np.corrcoef(a[g], b[g])[0, 1]) if g.sum() > 20 else None}
    res["layers_same"] = float((la[ok] == lb[ok]).mean())
    return res


def main() -> None:
    ids = sys.argv[1:] or [f"{i:02d}" for i in range(1, 21)]
    with ProcessPoolExecutor(5) as ex:
        rows = list(ex.map(one, ids))
    (OUT / "compare_stems.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print("id  " + "".join(f"| {s:7s} on A/B  same lvl  " for s in STEMS) + "| layers same")
    for r in rows:
        print(r["id"], *(f"| {100 * r[s]['on_a']:7.0f}/{100 * r[s]['on_b']:3.0f}    {100 * r[s]['same']:3.0f}  {100 * r[s]['level_agree']:3.0f}  " for s in STEMS), f"| {100 * r['layers_same']:3.0f}")
    for key in ("same", "balanced", "level_agree", "corr_all", "corr_agreed"):
        print(f"mean {key:12s}", {s: round(float(np.mean([r[s][key] for r in rows if r[s][key] is not None])), 3) for s in STEMS})
    print("mean layers same", round(float(np.mean([r["layers_same"] for r in rows])), 3))


if __name__ == "__main__":
    main()
