"""research/truth/third_opinion.py - Toms and cymbals checked by a second tool, LarsNet, which splits the drums into five parts.

A hit of ADTOF is M2 when ADTOF has it in the mix and in the drum stem, and the part of LarsNet (toms, or cymbals) jumps at the same
instant: by at least RISE_DB within 30 ms, to within UNDER_DB of the loud hits of that part. Fewer than ENOUGH such hits in a song: none
is M2, one song cannot be graded on a handful. A hit only the drum stem gives is kept as W: neither right nor wrong.
LarsNet has a licence for research only (CC BY-NC 4.0): it checks, nothing is learned from it and nothing of it ships.

    python -m research.truth.third_opinion      rewrites `drums.pieces.tom` and `.cymbal` of the 20 tracks (needs output/larsnet, run_larsnet.py)
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Sequence

import numpy as np

PARTS = {"tom": "toms", "cymbal": "cymbals"}
ALL_PARTS = ("toms", "hihat", "cymbals")
FPS = 100
UNDER_DB, RISE_DB = 20.0, 6.0
PART_UNDER_MIX_DB = 15.0        # a part far below the others holds only what leaks into it
APART = 6                       # frames
MATCH_S = 0.05
ENOUGH = 8


def level_db(path: Path) -> np.ndarray:
    import soundfile as sf

    y, sr = sf.read(path, dtype="float32")
    hop = sr // FPS
    n = len(y) // hop
    return 10.0 * np.log10((y[: n * hop].reshape(n, -1) ** 2).mean(1) + 1e-10)


def jumps(level: np.ndarray, top: float) -> np.ndarray:
    """Instants (s) where a part jumps."""
    n = len(level)
    before = np.array([level[max(0, i - 5): max(1, i)].min() for i in range(n)])
    peak = np.maximum.reduce([np.r_[level[j:], np.full(j, -100.0)] for j in range(3)])
    ok, slope = (peak - before > RISE_DB) & (peak > top - UNDER_DB), np.diff(level, prepend=level[:1])
    out, i = [], 0
    while i < n:
        if ok[i]:
            j = i + int(np.argmax(slope[i: i + 4]))
            out.append(j / FPS)
            i = j + APART
        else:
            i += 1
    return np.array(out)


def _near(times: Sequence[float], t: float) -> bool:
    return len(times) > 0 and float(np.min(np.abs(np.asarray(times) - t))) <= MATCH_S


def check(mix: List[list], stem: Sequence[float], heard: Sequence[float]) -> List[list]:
    """`mix`: hits of ADTOF in the mix, [time, strength]; `stem`: its instants in the drum stem; `heard`: the instants of LarsNet."""
    rows = []
    for t, strength in mix:
        level = "W" if not _near(stem, t) else "M2" if _near(heard, t) else "M1"
        rows.append([t, strength, level])
    if sum(r[2] == "M2" for r in rows) < ENOUGH:
        rows = [[t, s, "M1" if lv == "M2" else lv] for t, s, lv in rows]
    known = [r[0] for r in rows]
    rows += [[round(float(t), 3), 0.0, "W"] for t in stem if not _near(known, t)]
    return sorted(rows)


def of_track(out: Path, tid: str) -> Dict[str, List[list]]:
    adtof = json.loads((out / "adtof" / f"{tid}.json").read_text(encoding="utf-8"))
    levels = {part: level_db(out / "larsnet" / tid / f"{part}.flac") for part in ALL_PARTS}
    loud = {part: float(np.percentile(x, 99.5)) for part, x in levels.items()}
    return {piece: check(adtof["mix"].get(piece, []), [h[0] for h in adtof.get("stem", {}).get(piece, [])],
                         jumps(levels[part], max(loud[part], max(loud.values()) - PART_UNDER_MIX_DB))) for piece, part in PARTS.items()}


def ready(out: Path, tid: str) -> bool:
    return all((out / "larsnet" / tid / f"{part}.flac").exists() for part in ALL_PARTS)


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    for path in sorted((root / "truth" / "tracks").glob("[0-9][0-9].json")):
        truth = json.loads(path.read_text(encoding="utf-8"))
        checked = of_track(root / "analyzer_trials" / "output", path.stem)
        truth["drums"]["pieces"].update(checked)
        path.write_text(json.dumps(truth, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(path.stem, {k: "%d sure of %d" % (sum(r[2] == "M2" for r in v), len(v)) for k, v in checked.items()}, flush=True)


if __name__ == "__main__":
    main()
