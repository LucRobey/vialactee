"""Roadgame: where the count is off before and now, the two rules' mean evidence for 2 and 4 there, and one beat."""
from sweep2 import *
import importlib.util as _u
_s = _u.spec_from_file_location("diag2", HERE / "diagnose.py"); _m = _u.module_from_spec(_s); _s.loader.exec_module(_m); segs = _m.segs
s = [x for x in load_all() if x["id"] == "15"][0]
a, b = run(s), run(s, "pos+squash", 1., 1.5)
print("before", segs(s, a)); print("now   ", segs(s, b))
for t0, t1 in ((52, 100), (114, 138), (138, 163), (163, 212)):
    m = [j for j in np.flatnonzero(s["ok"]) if t0 <= s["bt"][j] < t1]
    for nm, k in (("B before", ("prod", 0, 0)), ("B now", ("pos+squash", 1., 1.5))):
        v = np.array([sweep.B_of(s["z"][s["g"][j]], *k) for j in m]); p = s["bp"][m]
        print(f"{t0}-{t1}s {nm:9s} mean on 1,3: {v[p % 2 == 1].mean():+.2f}  on 2,4: {v[p % 2 == 0].mean():+.2f}")
n = 0
for j in np.flatnonzero(s["ok"] & (s["bt"] > 138) & (s["bt"] < 163) & (s["bp"] % 2 == 1)):
    z = s["z"][s["g"][j]]
    if z[0] > .8 and z[1] > .3 and n < 3:
        n += 1; print(f"{s['bt'][j]:.2f} s truth {s['bp'][j]} before {a[s['g'][j]]} now {b[s['g'][j]]} z low mid high {np.round(z[:3], 2)} B0 before {z[1] + .5 * z[2]:.2f} B0 now {z[1] + .5 * z[2] - max(0, z[0]):.2f} B now {sweep.B_of(z, 'pos+squash', 1., 1.5):.2f}")
