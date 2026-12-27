"""How many bursts of sparkles of each Stalagmites land on a real hi-hat, over whole songs?

One wing of each mode is drawn on the 20 songs through the production Listener (5 s look-ahead). Each burst the mode starts is counted, right
within 60 ms of a hi-hat both drum tools hear, "metal" near a ride or a crash of ADTOF, wrong when no tool hears metal there.
cells: mean share of the canopy cells lit by a burst. Usage: count_sparkles.py [ids...]"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
MODES = ("Stalagmites_mode", "Stalagmites_hat_mode"); NEAR = 0.06

def song(tid):
    from modes.Mode import Mode
    from mood.api import create_mood_service
    from music.api import Listener
    from research.choreography import build_clips as bc
    from tools.choreography_probe import HOP, OfflineClock, step_listener, load_audio_mono
    from tools.listener_config import build_listener_infos
    track = next(t for t in bc.TRACKS["tracks"] if t["id"] == tid)
    mono = load_audio_mono(str(bc.REPO / bc.TRACKS["audio_dir"] / track["file"]))
    P = json.loads((bc.TRUTH_DIR / f"{tid}.json").read_text(encoding="utf-8"))["drums"]["pieces"]
    sure = np.array([r[0] for r in P["hat"] if r[2] == "M2"]); anyt = np.array([r[0] for r in P["hat"]]); metal = np.array([r[0] for r in P["cymbal"]])
    layout = bc.load_layout(); cfg = build_listener_infos(); cfg["fakeDelay"] = 5.0; n = len(mono) // HOP; T = {m: [] for m in MODES}; C = {m: [] for m in MODES}
    with OfflineClock() as clock:
        li = Listener(cfg); li.dynamic_audio_latency = 0.0
        mood = create_mood_service(auto_scene=True); Mode.bind_mood_colors(mood.colors()); Mode.bind_mood_modifiers(mood.modifiers())
        new = lambda m, seg: bc.load_mode(m)(m, seg.name, li, None, list(range(seg.size)), np.zeros((seg.size, 3), np.int32), {"tags": seg.tags, "orientation": seg.orientation})
        seg = next(s for s in layout.segments if new(MODES[0], s).fixture_parts[0] == "canopy")
        inst = {m: new(m, seg) for m in MODES}; buf = np.zeros((seg.size, 3), np.int32)
        for k in range(n + 300):
            step_listener(li, mono, k * HOP, clock)
            sc = getattr(li.context, "scene", None); mood.update(1 / 60, str(getattr(sc, "value", sc)) if sc is not None else None); Mode.bind_mood_modifiers(mood.modifiers())
            i = k - 300
            if i < 0: continue
            for m, x in inst.items():
                b = x._onsets; x.render(buffer=buf)
                if x._onsets != b: T[m].append(i / 60); C[m].append(float(x._crest.mean()))
    near = lambda a, t: np.zeros(len(a), bool) if not len(t) else np.array([np.abs(t - x).min() <= NEAR for x in a], bool)
    res = {"id": tid, "hats": len(sure), "minutes": n / 3600}
    for m in MODES:
        b = np.array(T[m]); h, a, c = near(b, sure), near(b, anyt), near(b, metal)
        res[m] = [len(b), int(h.sum()), int((c & ~a).sum()), int((~a & ~c).sum()), int(near(sure, b).sum()), float(np.mean(C[m])) if C[m] else 0.0]
    return res

if __name__ == "__main__":
    ids = sys.argv[1:] or [f"{i:02d}" for i in range(1, 21)]
    with ProcessPoolExecutor(8) as ex: R = list(ex.map(song, ids))
    Path(__file__).with_name("sparkles.json").write_text(json.dumps(R, indent=1))
    for m in MODES:
        t = np.array([r[m] for r in R]).sum(0); s = sum(r["hats"] for r in R); w = np.mean([r[m][5] for r in R])
        print(f"{m:24s} {int(t[0]):6d} bursts | on a sure hi-hat {100*t[1]/t[0]:3.0f}% | on a ride or crash {100*t[2]/t[0]:3.0f}% | no metal at all {100*t[3]/t[0]:3.0f}% | sure hi-hats given a burst {100*t[4]/s:3.0f}% | cells {100*w:.0f}%")
    for r in R: print(r["id"], "hats", r["hats"], *(f"| {r[m][0]:5d} bursts, none {100*r[m][3]/max(1,r[m][0]):3.0f}%, hats caught {100*r[m][4]/max(1,r['hats']):3.0f}%" for m in MODES))
