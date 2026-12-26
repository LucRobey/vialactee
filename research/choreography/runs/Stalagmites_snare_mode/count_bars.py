"""How many blue bars of each Stalagmites land on a real snare, over whole songs?

One pillar of each mode is drawn on the 20 songs through the production Listener (5 s look-ahead). A bar is counted when the
thrown height jumps up by at least 0.1 and reaches `height`, at most one per 0.1 s. It is right within 60 ms of a snare both drum
tools hear (rating other than W), wrong when neither tool hears one there; a snare only one tool hears counts neither way.
Heights 0.3 / 0.5 / 0.75 (0.75 strikes the rung). Usage: count_bars.py [ids...]
"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
MODES = ("Stalagmites_mode", "Stalagmites_snare_mode", "Stalagmites_snare_late_mode")
HEIGHTS, NEAR = (0.3, 0.5, 0.75), 0.06

def bars(jump, height, h):
    out = []
    for i in np.flatnonzero((jump >= 0.1) & (height >= h)):
        if not out or i - out[-1] >= 6: out.append(i)
    return np.array(out) / 60.0

def song(tid):
    from modes.Mode import Mode
    from mood.api import create_mood_service
    from music.api import Listener
    from research.choreography import build_clips as bc
    from tools.choreography_probe import HOP, OfflineClock, step_listener, load_audio_mono
    from tools.listener_config import build_listener_infos
    track = next(t for t in bc.TRACKS["tracks"] if t["id"] == tid)
    mono = load_audio_mono(str(bc.REPO / bc.TRACKS["audio_dir"] / track["file"]))
    truth = json.loads((bc.TRUTH_DIR / f"{tid}.json").read_text(encoding="utf-8"))
    rows = truth["drums"]["pieces"]["snare"]
    sure = np.array([r[0] for r in rows if r[2] != "W"]); anyt = np.array([r[0] for r in rows])
    seg = next(s for s in bc.load_layout().segments if "outer_pillar" in s.tags or s.seg_id.startswith("v"))
    cfg = build_listener_infos(); cfg["fakeDelay"] = 5.0; n = len(mono) // HOP
    H = {m: np.zeros(n) for m in MODES}; J = {m: np.zeros(n) for m in MODES}
    with OfflineClock() as clock:
        li = Listener(cfg); li.dynamic_audio_latency = 0.0
        mood = create_mood_service(auto_scene=True); Mode.bind_mood_colors(mood.colors()); Mode.bind_mood_modifiers(mood.modifiers())
        inst = {m: bc.load_mode(m)(m, seg.name, li, None, list(range(seg.size)), np.zeros((seg.size, 3), np.int32), {"tags": seg.tags, "orientation": seg.orientation}) for m in MODES}
        buf = np.zeros((seg.size, 3), np.int32)
        for k in range(n + 300):
            step_listener(li, mono, k * HOP, clock)
            sc = getattr(li.context, "scene", None); mood.update(1 / 60, str(getattr(sc, "value", sc)) if sc is not None else None); Mode.bind_mood_modifiers(mood.modifiers())
            i = k - 300
            if i < 0: continue
            for m, x in inst.items():
                b = x._hit_treble; x.render(buffer=buf)
                if i < n: H[m][i] = x._hit_treble; J[m][i] = x._hit_treble - b
    near = lambda a, t: np.zeros(len(a), bool) if not len(t) else np.array([np.abs(t - x).min() <= NEAR for x in a], bool)
    res = {"id": tid, "snares": len(sure)}
    for m in MODES:
        late = 5 / 60 if "late" in m else 0.0
        for h in HEIGHTS:
            b = bars(J[m], H[m], h) - late
            res[f"{m}|{h}"] = [len(b), int(near(b, sure).sum()), int((~near(b, anyt)).sum()), int(near(sure, b).sum())]
    return res

if __name__ == "__main__":
    ids = sys.argv[1:] or [f"{i:02d}" for i in range(1, 21)]
    with ProcessPoolExecutor(8) as ex: R = list(ex.map(song, ids))
    Path(__file__).with_name("bars.json").write_text(json.dumps(R, indent=1))
    for m in MODES:
        for h in HEIGHTS:
            t = np.array([r[f"{m}|{h}"] for r in R]).sum(0); s = sum(r["snares"] for r in R)
            print(f"{m:30s} height {h}: {t[0]:6d} bars, on a sure snare {100*t[1]/max(1,t[0]):3.0f}%, no snare at all {100*t[2]/max(1,t[0]):3.0f}%, snares given a bar {100*t[3]/s:3.0f}%")
    for r in R: print(r["id"], r["snares"], *(r[f"{m}|0.5"] for m in MODES[:2]))
