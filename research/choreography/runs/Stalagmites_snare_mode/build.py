"""Clips of today's Stalagmites, the snare version and the mixed version, as the lamps would show them.

Each picture goes through light_guard/flash_limit.py (the last step before the lamps), at full brightness, 60 pictures a second.
Then `serve.py` shows them at http://127.0.0.1:8768 .
"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from research.choreography import build_clips as bc, measures, records
from research.choreography.render import brightness, render_clip
from light_guard.flash_limit import FlashLimit
sys.path.insert(0, "tools/fake_controller")
from flash_counter import FlashCounter
V = (("today", "Stalagmites_mode", "Today", "the blue bars follow any sharp rise from 1.8 to 5 kHz"),
     ("snare", "Stalagmites_snare_mode", "With snare", "the blue bars follow the snare"),
     ("mixed", "Stalagmites_mixed_mode", "Mixed", "every sharp sound moves the blue bars a little, a snare throws them all the way"))
P = (("13", 30.0, 20.0), ("15", 0.0, 24.0), ("06", 0.0, 24.0), ("19", 278.0, 24.0))

def most(frames):
    c = FlashCounter(1, 3); m = 0
    for i, f in enumerate(frames):
        c.show(f.mean(axis=0), i / 60); m = max(m, int(c.per_lamp(i / 60)[0]))
    return m

def one(job):
    (tid, start, dur), (key, mode, label, text) = job
    p = bc.load_passage(tid, start, dur)
    raw = render_clip(bc.load_mode(mode), p.mono, p.layout, None, start, dur)
    lim = FlashLimit(p.layout.total); out = np.stack([lim.limit(f.reshape(-1).astype(np.float32), i / 60, 255.0) for i, f in enumerate(raw)]).reshape(raw.shape).astype(np.uint8)
    d = bc.CLIPS / f"{tid}_{int(start):04d}_Stalagmites_mixed"; d.mkdir(parents=True, exist_ok=True); out.tofile(d / f"{key}.bin")
    b = brightness(out)
    return tid, start, dur, {"key": key, "label": label, "text": text, "file": f"{key}.bin", "frames": len(out), "hidden": False, "mode": mode, "feed": key, "source": "today",
        "provides": [], "measures": {"kick_punch": measures.kick_punch(b, 60.0, p.kicks), "alive": measures.alive(b, p.silent)}}, most(raw), most(out), float(out.sum() / raw.sum())

if __name__ == "__main__":
    windows = []
    for tid, start, dur in P:                      # the stretch with the most sure snares, except where the start is given
        t = json.loads((bc.TRUTH_DIR / f"{tid}.json").read_text(encoding="utf-8"))
        s = np.array([r[0] for r in t["drums"]["pieces"]["snare"] if r[2] != "W"])
        if start == 0.0: start = float(max(range(20, int(t["track"]["duration"] - dur - 10), 4), key=lambda a: ((s >= a) & (s < a + dur)).sum()))
        windows.append((tid, start, dur))
    got = {}
    with ProcessPoolExecutor(6) as ex:
        for tid, start, dur, e, a, b, kept in ex.map(one, [(w, v) for w in windows for v in V]):
            got.setdefault((tid, start, dur), []).append(e); print(tid, start, e["label"], "| most flashes in a second:", a, "before the limit,", b, "after | light kept", round(100 * kept), "%", flush=True)
    for (tid, start, dur), vs in got.items():
        p = bc.load_passage(tid, start, dur)
        bc._finish(bc.CLIPS / f"{tid}_{int(start):04d}_Stalagmites_mixed", p, vs, kind="feeds", mode="Stalagmites_snare_mode", against=None, feed=None, errors={}, sources={v[1]: records.source_sha(records.mode_file(v[1])) for v in V})
