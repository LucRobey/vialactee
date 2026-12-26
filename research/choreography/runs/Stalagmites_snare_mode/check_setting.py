"""The setting of modes/Stalagmites_mode.py, before the flash limit, on the same analyzer: off = the mode as it was (a file given
as argument), on = the lab's snare version. Four passages, every value compared."""
import importlib.util, sys
from concurrent.futures import ProcessPoolExecutor
from research.choreography import build_clips as bc
from research.choreography.render import render_clip

def one(job):
    old_file, (tid, start, dur) = job
    spec = importlib.util.spec_from_file_location("stalagmites_before", old_file); old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
    from modes.Stalagmites_mode import Stalagmites_mode
    p = bc.load_passage(tid, start, dur); draw = lambda c, **i: render_clip(c, p.mono, p.layout, None, start, dur, infos=i)
    off, on = draw(Stalagmites_mode), draw(Stalagmites_mode, follow_snare=True)
    return tid, int((off != draw(old.Stalagmites_mode)).sum()), int((on != draw(bc.load_mode("Stalagmites_snare_mode"))).sum()), int((on != off).sum()), off.size

if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        for t, a, b, c, n in ex.map(one, [(sys.argv[1], w) for w in (("06", 248.0, 24.0), ("13", 30.0, 20.0), ("15", 52.0, 24.0), ("19", 278.0, 24.0))]):
            print(f"{t}: off against before {a}, on against the lab version {b}, on against off {c}, of {n} values")
