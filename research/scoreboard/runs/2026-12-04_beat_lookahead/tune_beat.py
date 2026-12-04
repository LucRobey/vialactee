"""Tuning of `beat` (work list M18), on the OPEN tracks only (split.json).

capture: play each open track through the production Listener and keep, per tick k (the music at k / 60 s, when it
         ARRIVES, 5 s before the speakers): the onset stream the beat tracker reads (`odf_buffer[-1]`), the kick
         stream (`kick_odf_buffer[-1]`), the rise of each of the 32 bands (`dE`), and production's tempo and
         confidence after the tick.
grading: production's `beat` slot recorded by the scoreboard (output/MultiBandOnsetAudioAnalyzer/<id>.npz, at speaker
         time on the song clock) and every variant, graded exactly as research/scoreboard/scoreboard.py grades
         `beats.t`: rising edges, beats inside a no-beat stretch dropped, grade.event_score at 50 ms on checked truth.

The check tracks are never read here.

    PY research/scoreboard/runs/2026-12-04_beat_lookahead/tune_beat.py capture
    PY research/scoreboard/runs/2026-12-04_beat_lookahead/tune_beat.py base
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))
CAPTURE = REPO / "research" / "scoreboard" / "output" / "tune_beat"
BASE_REC = REPO / "research" / "scoreboard" / "output" / "MultiBandOnsetAudioAnalyzer"
TRACKS = json.loads((REPO / "research" / "analyzer_trials" / "tracks.json").read_text(encoding="utf-8"))
SPLIT = json.loads((REPO / "research" / "scoreboard" / "split.json").read_text(encoding="utf-8"))
OPEN = [t for t in TRACKS["tracks"] if t["id"] in SPLIT["open"]]
FPS = 60.0
TOL = 0.05


def _capture_one(t: dict) -> str:
    from music.api import Listener
    from tools.choreography_probe import HOP, OfflineClock, load_audio_mono, step_listener
    from tools.listener_config import build_listener_infos

    mono = load_audio_mono(str(REPO / TRACKS["audio_dir"] / t["file"]))
    n = len(mono) // HOP
    with OfflineClock() as clock:
        listener = Listener(build_listener_infos())
        listener.dynamic_audio_latency = 0.0
        a = listener.analyzer
        nb = a.nb_bands
        odf = np.zeros(n, dtype=np.float32)
        kick = np.zeros(n, dtype=np.float32)
        rise = np.zeros((n, nb), dtype=np.float32)
        bpm = np.zeros(n, dtype=np.float32)
        conf = np.zeros(n, dtype=np.float32)
        for k in range(n):
            step_listener(listener, mono, k * HOP, clock)
            odf[k] = a.odf_buffer[-1]
            kick[k] = a.kick_odf_buffer[-1]
            rise[k] = a.dE[:nb]
            bpm[k] = a.bpm
            conf[k] = a.confidence_score
    CAPTURE.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(CAPTURE / f"{t['id']}.npz", odf=odf, kick=kick, rise=rise, bpm=bpm, conf=conf)
    return f"[{t['id']}] {n} ticks"


def capture() -> None:
    with ProcessPoolExecutor(max_workers=5) as pool:
        for line in pool.map(_capture_one, OPEN):
            print(line, flush=True)


def load() -> list:
    from research.scoreboard import grade
    data = []
    for t in OPEN:
        truth = json.loads((REPO / "research" / "truth" / "tracks" / f"{t['id']}.json").read_text(encoding="utf-8"))
        beats = [b for b in truth["beats"] if b["main"] and not b["no_beat"]]
        d = {"id": t["id"], "name": t["file"][:22], "truth": truth,
             "bt": np.array([b["t"] for b in beats]),
             "ok": np.array([b["level"] in grade.MAY_GRADE for b in beats]),
             "bpm_t": np.array([b["bpm"] or np.nan for b in beats], dtype=float),
             "nbr": [(r["start"], r["end"]) for r in truth["regions"].get("no_beat", [])]}
        with np.load(CAPTURE / f"{t['id']}.npz") as z:
            d["cap"] = {k: z[k].astype(float) for k in z.files}
        with np.load(BASE_REC / f"{t['id']}.npz", allow_pickle=True) as z:
            b = np.nan_to_num(z["beat"].astype(float)) > 0
        d["n"] = len(b)
        d["prod"] = np.flatnonzero(b & ~np.concatenate(([False], b[:-1]))) / FPS   # production beat times (speaker)
        data.append(d)
    return data


def score_track(d: dict, times: np.ndarray) -> dict:
    """The scoreboard's grading of `beat` on one track, from beat times on the song clock (s)."""
    from research.scoreboard import grade
    n = d["n"]
    fr = np.clip(np.round(np.asarray(times) * FPS).astype(int), 0, n - 1)
    fr = np.unique(fr)
    hits = fr / FPS
    nb = grade.regions_to_mask(d["nbr"], n, FPS)
    hits = hits[~nb[fr]]
    return grade.event_score(hits, d["bt"], TOL, d["ok"])


def score(data: list, times_of, show: bool = True, label: str = "") -> float:
    rs = [score_track(d, times_of(d)) for d in data]
    m = float(np.mean([r["f1"] for r in rs]))
    if show:
        found = np.mean([r["found"] for r in rs])
        right = np.nanmean([r["right"] for r in rs])
        off = np.nanmedian([r["offset_ms"] for r in rs])
        per = " ".join(f"{d['id']}:{100 * r['f1']:.0f}" for d, r in zip(data, rs))
        print(f"{label:34s} {100 * m:5.1f}  found {100 * found:3.0f}% right {100 * right:3.0f}% off {off:+4.0f}ms | {per}", flush=True)
    return m


def base() -> None:
    data = load()
    score(data, lambda d: d["prod"], label="production (recorded)")
    for sh in (-2, -1, 1, 2):
        score(data, lambda d, s=sh: d["prod"] + s / FPS, label=f"production shifted {sh:+d} tick")


# ---------------------------------------------------------------- onset streams

def onset(d: dict, kind: str) -> np.ndarray:
    """An onset stream per arrival tick, divided by its running spread (causal, 4 s)."""
    c = d["cap"]
    if kind == "odf":
        o = c["odf"]
    elif kind == "kick":
        o = c["kick"]
    elif kind == "flux":
        o = c["rise"].sum(1)
    elif kind == "logflux":
        o = np.log1p(10.0 * c["rise"]).sum(1)
    elif kind == "low":
        o = c["rise"][:, 0:6].sum(1)
    else:
        raise ValueError(kind)
    return o


def norm(o: np.ndarray, tau_s: float = 4.0) -> np.ndarray:
    a = 1.0 / (tau_s * FPS)
    out = np.empty_like(o)
    m = v = 0.0
    for k, x in enumerate(o):
        m += a * (x - m)
        v += a * (x * x - v)
        out[k] = x / (np.sqrt(max(v, 1e-12)) + 1e-9)
    return out


# ---------------------------------------------------------------- the look-ahead beat planner

def dp_beats(o: np.ndarray, period: np.ndarray, alpha: float = 100.0, lag: int = 240, every: int = 30,
             lo_r: float = 0.5, hi_r: float = 2.0) -> np.ndarray:
    """Beats on the song clock (ticks, float), planned live with `lag` ticks of audio heard after each beat.

    Score of a beat at tick k: C[k] = o[k] + max over p of ( C[p] - alpha * log((k - p) / T)^2 ), p within
    [k - hi_r T, k - lo_r T], T the beat period in ticks at k. Every `every` ticks, the best chain ending in the last
    period is traced back and the beats older than `lag` ticks are committed."""
    n = len(o)
    C = np.zeros(n)
    P = np.full(n, -1, dtype=int)
    out: list = []
    bound = 0
    for k in range(n):
        T = period[k]
        hi = k - int(round(lo_r * T))
        lo = max(0, k - int(round(hi_r * T)))
        if hi >= lo and hi >= 0:
            ps = np.arange(lo, hi + 1)
            v = C[lo:hi + 1] - alpha * np.log((k - ps) / T) ** 2
            j = int(np.argmax(v))
            C[k] = o[k] + v[j]
            P[k] = lo + j
        else:
            C[k] = o[k]
        if (k + 1) % every == 0 or k == n - 1:
            last = k == n - 1
            cut = n if last else k + 1 - lag
            if cut <= bound:
                continue
            a = max(0, k - int(round(T)))
            b = a + int(np.argmax(C[a:k + 1]))
            chain = []
            while b >= bound and b >= 0:
                if b < cut:
                    chain.append(b)
                b = P[b]
            for b in reversed(chain):
                if not out or b - out[-1] >= 0.4 * period[b]:
                    out.append(b)
            bound = cut
    return np.array(out, dtype=float)


def sub_tick(o: np.ndarray, beats: np.ndarray) -> np.ndarray:
    """Parabolic refinement of each beat on the onset stream (fraction of a tick)."""
    out = beats.copy()
    n = len(o)
    for i, b in enumerate(beats.astype(int)):
        if 0 < b < n - 1:
            y0, y1, y2 = o[b - 1], o[b], o[b + 1]
            den = y0 - 2 * y1 + y2
            if den < -1e-9:
                out[i] = b + float(np.clip(0.5 * (y0 - y2) / den, -0.5, 0.5))
    return out


def comb_scores(o: np.ndarray, k: int, win: int, periods: np.ndarray, harm: int = 4) -> np.ndarray:
    """How regular the onsets of the last `win` ticks are at each period: mean of the autocorrelation at 1..harm periods."""
    a = max(0, k + 1 - win)
    x = o[a:k + 1] - o[a:k + 1].mean()
    n = len(x)
    if n < 60:
        return np.zeros(len(periods))
    e = float(x @ x) + 1e-9
    out = np.zeros(len(periods))
    for i, T in enumerate(periods):
        s, c = 0.0, 0
        for h in range(1, harm + 1):
            L = h * T
            l0 = int(L)
            fr = L - l0
            if l0 + 1 >= n:
                break
            r0 = float(x[l0:] @ x[:n - l0]) / e
            r1 = float(x[l0 + 1:] @ x[:n - l0 - 1]) / e
            s += (1 - fr) * r0 + fr * r1
            c += 1
        out[i] = s / max(c, 1)
    return out


GRID_BPM = np.arange(60.0, 200.5, 1.0)


def own_period(d: dict, win_s: float = 8.0, every: int = 30, ratio: float = 1.3, kind: str = "flux") -> np.ndarray:
    """Production's period, replaced by the most regular period of the onsets when that one is `ratio` times more
    regular and is not production's tempo, its double or its half (then the octave closest to production's)."""
    key = ("own", win_s, every, ratio, kind)
    if key in d:
        return d[key]
    o = d[("o", kind)] if ("o", kind) in d else norm(onset(d, kind))
    prod_T = 60.0 * FPS / np.clip(d["cap"]["bpm"], 40, 240)
    grid_T = 60.0 * FPS / GRID_BPM
    out = prod_T.copy()
    cur = None
    win = int(win_s * FPS)
    for k in range(len(o)):
        if k % every == 0 and k >= win // 2:
            S = comb_scores(o, k, win, grid_T)
            Tp = prod_T[k]
            sp = comb_scores(o, k, win, np.array([Tp, Tp / 2, Tp * 2]))
            sp_best = sp[0]
            j = int(np.argmax(S))
            Tb = grid_T[j]
            r = np.log2(Tb / Tp)
            octave = abs(r - round(r)) < 0.06
            if not octave and S[j] > ratio * max(sp_best, 1e-3):
                # the octave of Tb closest to production's
                cur = Tb * 2.0 ** round(np.log2(Tp / Tb))
            else:
                cur = None
        if cur is not None:
            out[k] = cur
    d[key] = out
    return out


def period_of(d: dict, mode: str = "prod") -> np.ndarray:
    """Beat period in ticks per arrival tick."""
    if mode == "prod":
        return 60.0 * FPS / np.clip(d["cap"]["bpm"], 40, 240)
    return own_period(d, **mode)


def planner(d: dict, kind="odf", shift=0.0, tempo="prod", **kw) -> np.ndarray:
    key = ("o", kind)
    if key not in d:
        d[key] = norm(onset(d, kind))
    b = dp_beats(d[key], period_of(d, tempo), **kw)
    return (b + shift) / FPS


def snap(d: dict, w: int = 3, kind="odf", shift=0.0) -> np.ndarray:
    """Production's beats, each moved to the strongest onset within w ticks (the onsets around it are known)."""
    key = ("o", kind)
    if key not in d:
        d[key] = norm(onset(d, kind))
    o = d[key]
    fr = np.round(d["prod"] * FPS).astype(int)
    out = []
    for f in fr:
        a, b = max(0, f - w), min(len(o), f + w + 1)
        out.append(a + int(np.argmax(o[a:b])) if b > a else f)
    return (np.array(out, dtype=float) + shift) / FPS


def first() -> None:
    data = load()
    score(data, lambda d: d["prod"], label="production")
    for w in (2, 3, 5):
        for sh in (0, 1):
            score(data, lambda d, w=w, sh=sh: snap(d, w, "odf", sh), label=f"snap odf w={w} shift={sh}")
    for kind in ("odf", "flux", "logflux"):
        for sh in (0, 1):
            score(data, lambda d, k=kind, sh=sh: planner(d, k, sh), label=f"planner {kind} a=100 shift={sh}")


def sweep() -> None:
    data = load()
    for a in (25.0, 50.0, 200.0, 400.0):
        score(data, lambda d, a=a: planner(d, "flux", 0, alpha=a), label=f"flux alpha={a:.0f}")
    for lag in (0, 60, 120, 180, 270):
        score(data, lambda d, L=lag: planner(d, "flux", 0, lag=L), label=f"flux lag={lag}")
    for kind in ("low", "kick"):
        score(data, lambda d, k=kind: planner(d, k, 0), label=f"planner {kind}")
    score(data, lambda d: planner(d, "flux", 0, every=10), label="flux every=10")
    score(data, lambda d: planner(d, "flux", 0, lo_r=0.67, hi_r=1.5), label="flux window 0.67..1.5 T")


def look(track: str = "19") -> None:
    """Per 20 s of one track: truth tempo, production's tempo, F1 of production and of the planner."""
    data = [d for d in load() if d["id"] == track]
    d = data[0]
    pl = planner(d, "flux", 0, lag=180)
    pr = d["prod"]
    bpm = d["cap"]["bpm"]
    for t0 in np.arange(0, d["n"] / FPS, 20.0):
        m = (d["bt"] >= t0) & (d["bt"] < t0 + 20)
        if not m.any():
            print(f"{t0:5.0f}s  no graded truth beat")
            continue
        sub = dict(d, bt=d["bt"][m], ok=d["ok"][m])
        f = lambda x: score_track(sub, x[(x >= t0) & (x < t0 + 20)])
        rp, rl = f(pr), f(pl)
        tb = np.nanmedian(d["bpm_t"][m])
        print(f"{t0:5.0f}s  truth {tb:5.1f} bpm ({m.sum():3d} beats, {d['ok'][m].mean() * 100:3.0f}% checked)  ours {np.median(bpm[int((t0 + 5) * FPS):int((t0 + 25) * FPS)]):5.1f}  "
              f"prod F1 {100 * rp['f1']:3.0f} ({100 * rp['found']:3.0f}/{100 * rp['right']:3.0f})  planner F1 {100 * rl['f1']:3.0f} ({100 * rl['found']:3.0f}/{100 * rl['right']:3.0f}) off {rl['offset_ms']:+.0f}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "moment":
        # one beat of You Know I'm No Good worked through
        d = [x for x in load() if x["id"] == "09"][0]
        o = norm(onset(d, "flux"))
        d[("o", "flux")] = o
        Tm = dict(win_s=10.0, ratio=1.2)
        per = period_of(d, Tm)
        pl = np.round(planner(d, "flux", 0, tempo=Tm, lag=180) * FPS).astype(int)
        t0 = 60.0
        pt = d["prod"]
        for t in d["bt"][d["bt"] > 30.0]:
            ep = np.min(np.abs(pt - t))
            el = np.min(np.abs(pl / FPS - t))
            if ep > 0.06 and el < 0.03:
                t0 = t - 0.7
                print(f"production misses the truth beat at {t:.3f} s by {1000 * ep:.0f} ms; the planner is {1000 * el:.0f} ms off")
                break
        tb = d["bt"][d["bt"] >= t0][:3]
        print("truth beats", np.round(tb, 3))
        print("production beats", np.round(d["prod"][(d["prod"] >= t0 - 0.05) & (d["prod"] < tb[-1] + 0.1)], 3))
        print("planned beats", np.round(pl[(pl >= t0 * FPS - 3) & (pl < tb[-1] * FPS + 6)] / FPS, 3))
        k1 = int(round(tb[1] * FPS))
        print("production bpm at", k1, "=", d["cap"]["bpm"][k1], "period ticks", per[k1])
        print("onset o around the 2nd truth beat (ticks, value):")
        for k in range(k1 - 4, k1 + 5):
            print(f"  tick {k} ({k / FPS:.3f} s)  raw {d['cap']['rise'][k].sum():7.2f}  o {o[k]:5.2f}")
        # the planner's choice at the planned beat nearest k1
        b = pl[np.argmin(np.abs(pl - k1))]
        # recompute C to show the step
        n = b + 1
        C = np.zeros(n); P = np.full(n, -1)
        for k in range(n):
            T = per[k]; hi = k - int(round(0.5 * T)); lo = max(0, k - int(round(2 * T)))
            if hi >= lo and hi >= 0:
                ps = np.arange(lo, hi + 1); v = C[lo:hi + 1] - 100.0 * np.log((k - ps) / T) ** 2
                j = int(np.argmax(v)); C[k] = o[k] + v[j]; P[k] = lo + j
            else:
                C[k] = o[k]
        T = per[b]; p = P[b]
        print(f"planned beat at tick {b} ({b / FPS:.3f} s); period T = {T:.2f} ticks; previous beat p = {p} ({p / FPS:.3f} s), gap {b - p} ticks")
        for q in (p - 2, p - 1, p, p + 1, p + 2):
            pen = 100.0 * np.log((b - q) / T) ** 2
            print(f"   candidate p={q}: C[p] = {C[q]:8.2f}  penalty 100*log({b - q}/{T:.2f})^2 = {pen:6.2f}  total {C[q] - pen:8.2f}")
        print(f"   o[k] = {o[b]:.2f}; C[k] = {C[b]:.2f}")
    elif cmd == "stats":
        import json as _j
        ck = _j.loads((REPO / "research" / "scoreboard" / "output" / "check" / "2026-12-04_beat_lookahead.json").read_text(encoding="utf-8"))["models"]
        for m in ck:
            det = [ck[m][t]["signals"]["beat"]["detail"] for t in sorted(ck[m])]
            print("check", m[:24], f"found {100 * np.mean([x['found'] for x in det]):.0f}% right {100 * np.mean([x['right'] for x in det]):.0f}% offset {np.median([x['offset_ms'] for x in det]):+.0f} ms")
        data = load()
        rec = REPO / "research" / "scoreboard" / "output" / "LookaheadBeatAudioAnalyzer"
        def live(d):
            with np.load(rec / f"{d['id']}.npz", allow_pickle=True) as z:
                b = np.nan_to_num(z["beat"].astype(float)) > 0
            return np.flatnonzero(b & ~np.concatenate(([False], b[:-1]))) / FPS
        score(data, lambda d: d["prod"], label="open production")
        score(data, live, label="open candidate (live)")
    elif cmd == "live":
        # the candidate as recorded by the grade, against the offline replay of its rule
        data = load()
        T = dict(win_s=10.0, ratio=1.2)
        rec = REPO / "research" / "scoreboard" / "output" / "LookaheadBeatAudioAnalyzer"
        for d in data:
            with np.load(rec / f"{d['id']}.npz", allow_pickle=True) as z:
                b = np.nan_to_num(z["beat"].astype(float)) > 0
            live = np.flatnonzero(b & ~np.concatenate(([False], b[:-1])))
            off = np.round(planner(d, "flux", 0, tempo=T, lag=180) * FPS).astype(int)
            dd = np.array([live[np.argmin(np.abs(live - x))] - x for x in off]) if len(live) else np.array([])
            vals, cnt = np.unique(np.clip(dd, -5, 5), return_counts=True)
            print(f"[{d['id']}] live {len(live)} offline {len(off)}  live-offline ticks: " + " ".join(f"{v:+d}:{c}" for v, c in zip(vals, cnt)))
    elif cmd == "tempo2":
        data = load()
        for ratio, win in ((1.0, 10.0), (1.1, 10.0), (1.2, 14.0), (1.1, 14.0), (1.2, 8.0)):
            score(data, lambda d, r=ratio, w=win: planner(d, "flux", 0, tempo=dict(win_s=w, ratio=r), lag=180),
                  label=f"own tempo win={win:.0f}s ratio={ratio}")
        T = dict(win_s=10.0, ratio=1.2)
        score(data, lambda d: planner(d, "flux", 0, tempo=T, lag=0), label="own 10/1.2 lag 0")
        score(data, lambda d: planner(d, "flux", 0, tempo=T, lag=240), label="own 10/1.2 lag 240")
        score(data, lambda d: planner(d, "logflux", 0, tempo=T, lag=180), label="own 10/1.2 logflux")
        score(data, lambda d: planner(d, "flux", 0, tempo=T, lag=180, alpha=30.0), label="own 10/1.2 alpha 30")
        score(data, lambda d: planner(d, "flux", 0, tempo=T, lag=180, alpha=300.0), label="own 10/1.2 alpha 300")
    elif cmd == "tempo":
        data = load()
        score(data, lambda d: planner(d, "flux", 0, lag=180), label="planner flux lag 180, prod tempo")
        for ratio in (1.2, 1.5, 2.0):
            for win in (6.0, 10.0):
                score(data, lambda d, r=ratio, w=win: planner(d, "flux", 0, tempo=dict(win_s=w, ratio=r), lag=180),
                      label=f"own tempo win={win:.0f}s ratio={ratio}")
    elif cmd == "look":
        look(*sys.argv[2:])
    else:
        {"capture": capture, "base": base, "first": first, "sweep": sweep}[cmd]()
