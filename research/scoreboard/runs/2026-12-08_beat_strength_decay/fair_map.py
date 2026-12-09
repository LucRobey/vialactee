import sys
sys.path.insert(0, "research/scoreboard/runs/2026-12-08_beat_strength_decay")
import tune_decay as t
data = t.load()
for fl, fu in ((-20, -3), (-15, -3), (-12, -3), (-15, -6)):
    a = t.score(data, lambda d: t.rule(d, "prod", floor=fl, full=fu))
    b = t.score(data, lambda d: t.rule(d, "soft", 6, 0.3, mix=0.5, floor=fl, full=fu))
    print(f"map {fl}..{fu}: production rule {100*a[0]:.1f} | {a[1]}")
    print(f"map {fl}..{fu}: soft 6/0.3/0.5  {100*b[0]:.1f} | {b[1]}")
for h in (0.08, 0.1, 0.13):
    a = t.score(data, lambda d: t.rule(d, "prod", half=h, floor=-15, full=-3))
    b = t.score(data, lambda d: t.rule(d, "soft", 6, 0.3, mix=0.5, half=h, floor=-15, full=-3))
    print(f"window {h}, map -15..-3: production rule {100*a[0]:.1f} | soft {100*b[0]:.1f} | {b[1]}")
