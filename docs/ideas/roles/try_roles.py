"""Do scene roles carry over to another chandelier? Research script, reads the engine and changes nothing.

1. Compute tags (tier, half, pos) from fixture positions and compare them with the tags typed by hand.
2. Give the real casting code invented chandeliers and count the draws it accepts.
3. Count the room effects that recognise the 11 fixtures of the current chandelier by name.
Run from the repository root:  python docs/ideas/roles/try_roles.py
"""
import json
import pathlib
import random
import re
import statistics
import sys
import warnings

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from transitions.api import LayerSpec, SegmentDescriptor  # noqa: E402
from transitions.casting import cast_transition  # noqa: E402
from transitions.fakes import FAKE_MODE_PROFILES  # noqa: E402
from transitions.layers import apply_layers  # noqa: E402
from transitions.memory import TransitionMemory  # noqa: E402
from transitions.policy import compile_policy, get_default_policy  # noqa: E402

warnings.simplefilter("ignore")


def roles(fixtures):
    """fixtures: {id: (x0, y0, x1, y1)}, y grows downward. Returns {id: set of tags}."""
    mid = {k: ((a + c) / 2, (b + d) / 2) for k, (a, b, c, d) in fixtures.items()}
    cut = statistics.median(m[0] for m in mid.values())
    top, low = min(min(f[1], f[3]) for f in fixtures.values()), max(max(f[1], f[3]) for f in fixtures.values())
    tags = {}
    for k, (a, b, c, d) in fixtures.items():
        vertical = abs(d - b) > abs(c - a)
        tags[k] = {"orientation:" + ("vertical" if vertical else "horizontal"), "half:" + ("left" if mid[k][0] < cut else "right")}
        if not vertical:
            h = (mid[k][1] - top) / max(1, low - top)
            tags[k].add("tier:" + ("canopy" if h < 0.25 else "mid" if h < 0.6 else "low"))
    standing = sorted((k for k in fixtures if "orientation:vertical" in tags[k]), key=lambda k: mid[k][0])
    for i, k in enumerate(standing):
        tags[k].add("pos:" + ("outer" if i in (0, len(standing) - 1) else "inner"))
    return tags


def real(name):
    raw = json.loads((ROOT / "config" / name).read_text(encoding="utf-8"))
    segs = [s for k, v in raw.items() if k.startswith("segs_") for s in v]
    fx = {s["id"]: (s["start"]["x"], s["start"]["y"], s["start"]["x"] + s["step"]["x"] * s["size"], s["start"]["y"] + s["step"]["y"] * s["size"]) for s in segs}
    return fx, {s["id"]: set(s["tags"]) | {"orientation:" + s["orientation"]} for s in segs}


CHANDELIERS = {
    "Today, 11 strips": real("segments_full.json")[0],
    "Ladder, 7 bars": {f"b{i}": (40 * (i % 2), 40 * i, 300 + 40 * (i % 2), 40 * i) for i in range(7)},
    "Curtain, 9 drops": {f"d{i}": (45 * i, 0, 45 * i, 120 + 70 * (i % 3)) for i in range(9)},
    "Three frames": {f"f{n}{s}": q for n, (x, y, w) in enumerate(((0, 60, 110), (150, 0, 150), (340, 90, 100)))
                     for s, q in {"t": (x, y, x + w, y), "b": (x, y + w, x + w, y + w), "l": (x, y, x, y + w), "r": (x + w, y, x + w, y + w)}.items()},
    "Star, 8 rays": {f"r{i}": (200, 120, 200 + 180 * c, 120 + 110 * s) for i, (c, s) in enumerate(
        ((1, 0), (.7, .7), (0, 1), (-.7, .7), (-1, 0), (-.7, -.7), (0, -1), (.7, -.7)))},
}


SCENE = (("orientation:vertical", "Power Bar"), ("tier:canopy", "Chromatic Chaser"), ("the rest", ""))  # "" = AUTO


def play(tags, draws=300):
    """Resolve SCENE on one chandelier, draw it with the engine's own caster, and check every draw."""
    names = tuple(p.name for p in FAKE_MODE_PROFILES)
    segs = tuple(SegmentDescriptor("Segment " + k, "vertical" if "orientation:vertical" in v else "horizontal", names, names[0],
                                   id=k, tags=tuple(sorted(v))) for k, v in tags.items())
    left, layers = set(tags), []
    for role, effect in SCENE:
        ids = tuple(k for k in tags if k in left and (role == "the rest" or role in tags[k]))
        left -= set(ids)
        if ids:  # a role nobody fills is skipped, and "the rest" takes what is left
            layers.append(LayerSpec(ids, effect))
    policy = apply_layers(compile_policy(get_default_policy(segs), segs, FAKE_MODE_PROFILES), layers, segs)
    memory, rng, good, looks = TransitionMemory(), random.Random(7), 0, set()
    for _ in range(draws):
        cast = cast_transition(policy, {"energy": .6, "punch": .5, "rhythm": .6, "complexity": .4}, segs, memory, rng=rng).full_cast_by_id
        good += set(cast) == set(tags) and all(not l.effect or cast[k] == l.effect for l in layers for k in l.segments)
        looks.add(tuple(sorted(cast.items())))
    return [len(l.segments) for l in layers], good, len(looks)


def main():
    for f in ("segments_full.json", "segments_small.json"):
        fx, hand = real(f)
        mine = roles(fx)
        for kind in ("orientation", "tier", "half", "pos"):
            typed = {k: {t for t in v if t.startswith(kind + ":")} for k, v in hand.items()}
            typed = {k: v for k, v in typed.items() if v}
            bad = [k for k, v in typed.items() if not v <= mine[k]]
            print(f"{f:22} {kind:12} {len(typed) - len(bad)} of {len(typed)} as typed by hand", "different: " + ", ".join(bad) if bad else "")
    print()
    for name, fx in CHANDELIERS.items():
        tags = roles(fx)
        found = sorted({t for v in tags.values() for t in v})
        try:
            sizes, good, looks = play(tags)
            print(f"{name:18} {len(fx):2} fixtures, layers of {sizes}, {good} of 300 draws obey, {looks} different looks. {' '.join(found)}")
        except Exception as e:  # noqa: BLE001 - the refusal is the result
            print(f"{name:18} refused: {type(e).__name__}: {e}")
    print()
    byname = sorted(p.stem for p in (ROOT / "modes").glob("*_mode.py")
                    if re.search(r"utils\.cast|Cast_mode_base|Ensemble_mode_base", p.read_text(encoding="utf-8")))
    allroom = sorted(p.stem for p in (ROOT / "modes").glob("*_mode.py") if re.search(r"IS_GLOBAL\s*(:\s*bool\s*)?=\s*True|Cast_mode_base|Ensemble_mode_base", p.read_text(encoding="utf-8")))
    print(len(allroom), "room effects:", ", ".join(allroom))
    print(len(byname), "of them know the fixtures by name:", ", ".join(byname))


if __name__ == "__main__":
    main()
