"""Tuning of the third tempo pass (work list M14), on the OPEN tracks only (split.json).

The question: when production's octave judge halves a fast tempo B, is the song really slow (played with eighth
notes, the halving is right) or really fast (Piece of My Heart, Message In A Bottle: the halving is wrong)?
Idea under test: how fast the notes change. In a slow song the bass and the harmony change at most once per slow
beat; in a fast rock song the bass often changes on every fast beat.

capture: play each open track through the production Listener and keep, per tick k (audio arriving at k / 60 s):
         the 32 band levels, the 12 chroma values of the front end, the onset stream, the analyzer's tempo B and
         the octave judge's decision.
look:    per track, the note-change measures at production's tempo, while the judge says "half".
replay:  a veto rule offline: where the judge says half and the veto says "really fast", the tempo is not halved.
         Graded with grade.tempo_score at speaker time (shifted by the 5 s look-ahead), as the scoreboard does.

The check tracks are never read here.

    PY research/scoreboard/runs/2026-12-08_bpm_harmonic_rhythm/tune_rhythm.py capture
    PY research/scoreboard/runs/2026-12-08_bpm_harmonic_rhythm/tune_rhythm.py look
    PY research/scoreboard/runs/2026-12-08_bpm_harmonic_rhythm/tune_rhythm.py replay
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
CAPTURE = REPO / "research" / "scoreboard" / "output" / "tune_rhythm"
TRACKS = json.loads((REPO / "research" / "analyzer_trials" / "tracks.json").read_text(encoding="utf-8"))
SPLIT = json.loads((REPO / "research" / "scoreboard" / "split.json").read_text(encoding="utf-8"))
OPEN = [t for t in TRACKS["tracks"] if t["id"] in SPLIT["open"]]
FPS = 60.0
LEAD = 300
M = 300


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
        lev = np.zeros((n, nb), dtype=np.float32)
        chroma = np.zeros((n, 12), dtype=np.float32)
        odf = np.zeros(n, dtype=np.float32)
        bpm = np.zeros(n, dtype=np.float32)
        half = np.zeros(n, dtype=bool)
        for k in range(n):
            step_listener(listener, mono, k * HOP, clock)
            lev[k] = a.ingestion.multiband_fft_values[:nb]
            chroma[k] = a.ingestion.chroma_values
            odf[k] = a.odf_buffer[-1]
            bpm[k] = a.bpm
            half[k] = a._octave.half
    CAPTURE.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(CAPTURE / f"{t['id']}.npz", lev=lev, chroma=chroma, odf=odf, bpm=bpm, half=half)
    return f"[{t['id']}] {n} ticks"


def _bass_one(t: dict) -> str:
    """Bass chroma per tick from the same 4096-sample window as the front end (offline, not on the installation):
    the FFT magnitudes between 45 Hz and 330 Hz, each bin added to its nearest pitch class."""
    from tools.choreography_probe import HOP, load_audio_mono

    mono = load_audio_mono(str(REPO / TRACKS["audio_dir"] / t["file"]))
    n = len(mono) // HOP
    N, SR = 4096, 44100
    f = np.fft.rfftfreq(N, 1.0 / SR)
    sel = np.where((f >= 45.0) & (f <= 330.0))[0]
    pc = np.round(69 + 12 * np.log2(f[sel] / 440.0)).astype(int) % 12
    P = np.zeros((len(sel), 12))
    P[np.arange(len(sel)), pc] = 1.0
    win = np.hanning(N)
    out = np.zeros((n, 12), dtype=np.float32)
    pad = np.concatenate([np.zeros(N), mono])
    for k0 in range(0, n, 512):
        ks = np.arange(k0, min(n, k0 + 512))
        idx = (ks[:, None] + 1) * HOP + np.arange(N)[None, :]   # in `pad`: the window ending at the end of tick k
        frames = pad[idx] * win
        mag = np.abs(np.fft.rfft(frames, axis=1))[:, sel]
        out[ks] = mag @ P
    np.save(CAPTURE / f"{t['id']}_bass.npy", out)
    return f"[{t['id']}] bass chroma"


def capture_bass() -> None:
    with ProcessPoolExecutor(max_workers=5) as pool:
        for line in pool.map(_bass_one, OPEN):
            print(line, flush=True)


def capture() -> None:
    with ProcessPoolExecutor(max_workers=5) as pool:
        for line in pool.map(_capture_one, OPEN):
            print(line, flush=True)


def load() -> list:
    data = []
    for t in OPEN:
        truth = json.loads((REPO / "research" / "truth" / "tracks" / f"{t['id']}.json").read_text(encoding="utf-8"))
        with np.load(CAPTURE / f"{t['id']}.npz") as z:
            cap = {k: z[k] for k in z.files}
        bass = CAPTURE / f"{t['id']}_bass.npy"
        if bass.exists():
            cap["bass"] = np.load(bass)
        data.append({"id": t["id"], "name": t["file"][:22], "cap": cap, "truth": truth})
    return data


def truth_bpm(tr: dict) -> float:
    beats = [b for b in tr["beats"] if b["main"] and not b["no_beat"]]
    return float(np.median([b["bpm"] for b in beats]))


def beat_sync(x: np.ndarray, end: int, bpm: float, win: int = M) -> np.ndarray:
    """Means of the rows of `x` over consecutive beats of `bpm`, in the window of `win` ticks ending at `end`.

    The phase is the one where the onset energy is concentrated is not known here, so the segments start at the
    window's start; the measures below compare segment to segment and use both parities."""
    tau = 60.0 * FPS / bpm
    lo = end - win
    nseg = int(win // tau)
    out = np.zeros((nseg, x.shape[1]))
    for i in range(nseg):
        a, b = lo + int(round(i * tau)), lo + int(round((i + 1) * tau))
        out[i] = x[a:b].mean(axis=0)
    return out


def change(seg: np.ndarray) -> np.ndarray:
    """1 - cosine between consecutive rows: 0 = the same notes, 1 = nothing in common."""
    a, b = seg[:-1], seg[1:]
    num = (a * b).sum(axis=1)
    den = np.sqrt((a * a).sum(axis=1) * (b * b).sum(axis=1)) + 1e-9
    return 1.0 - num / den


def measures(cap: dict, end: int, b: float) -> dict:
    ch = cap["chroma"].astype(float)
    # chroma change between consecutive fast beats, and between consecutive pairs of fast beats (slow beats)
    c1 = change(beat_sync(ch, end, b))
    c2 = change(beat_sync(ch, end, b / 2.0))
    # parity: change at even boundaries against odd ones (a slow song changes on one parity only)
    ev, od = c1[0::2].mean(), c1[1::2].mean()
    # the same on the low bands' shape (band 0..3 normalised): bass pitch moves energy between these bands
    lo = cap["lev"][:, 0:4].astype(float)
    l1 = change(beat_sync(lo, end, b))
    lev_ev, lev_od = l1[0::2].mean(), l1[1::2].mean()
    return {
        "c_fast": float(c1.mean()), "c_slow": float(c2.mean()),
        "c_par": float(min(ev, od) / (max(ev, od) + 1e-9)),
        "l_fast": float(l1.mean()), "l_par": float(min(lev_ev, lev_od) / (max(lev_ev, lev_od) + 1e-9)),
    }


KICK = ((0, 2.0), (1, 1.8), (2, 1.2))
SNARE = ((4, 1.2), (5, 1.2), (14, 0.8), (15, 0.8), (16, 0.8))


def rises(cap: dict) -> dict:
    if "_st" not in cap:
        lev = cap["lev"].astype(float)
        rise = np.zeros_like(lev)
        rise[1:] = np.maximum(0.0, lev[1:] - lev[:-1])
        cap["_st"] = {"kick": sum(w * rise[:, b] for b, w in KICK), "snare": sum(w * rise[:, b] for b, w in SNARE),
                      "hat": 0.30 * rise[:, 22:32].sum(axis=1), "odf": cap["odf"].astype(float)}
    return cap["_st"]


def fold(x: np.ndarray, end: int, period: float, win: int = M) -> np.ndarray:
    """Mean of the stream `x` at each phase of a cycle of `period` ticks, over the window ending at `end`,
    smoothed by +-3 ticks (the width of the judge's pulses)."""
    seg = x[max(0, end - win):end]
    nb = max(8, int(round(period)))
    ph = ((np.arange(len(seg)) % period) / period * nb).astype(int) % nb
    h = np.bincount(ph, weights=seg, minlength=nb) / np.maximum(1, np.bincount(ph, minlength=nb))
    return np.array([h[np.arange(i - 3, i + 4) % nb].mean() for i in range(nb)])


def half_cycle_ratio(x: np.ndarray, end: int, period: float, win: int = M) -> float:
    """On a cycle of `period` ticks: the stream at its loudest phase against the same phase half a cycle later.
    1 = it repeats every half cycle as strongly, 0 = only once per cycle."""
    h = fold(x, end, period, win)
    j = int(np.argmax(h))
    return float(h[(j + len(h) // 2) % len(h)] / (h[j] + 1e-9))


def look_snare() -> None:
    print("while the judge says half: the stream's repeat at half of a 4-fast-beat cycle (1 = every 2 fast beats)")
    for d in load():
        cap = d["cap"]
        st = rises(cap)
        n = len(cap["bpm"])
        rows = []
        for end in range(M, n, 60):
            b = float(cap["bpm"][end])
            if not cap["half"][end]:
                continue
            tau = 60.0 * FPS / b
            rows.append([half_cycle_ratio(st[s], end, 4 * tau, w) for s in ("snare", "kick", "hat", "odf") for w in (M, 2 * M)])
        if not rows:
            continue
        r = np.median(np.array(rows), axis=0)
        print(f"{d['id']} {d['name']:22s} truth {truth_bpm(d['truth']):6.1f} n {len(rows):4d}  "
              f"snare {r[0]:.2f}/{r[1]:.2f}  kick {r[2]:.2f}/{r[3]:.2f}  hat {r[4]:.2f}/{r[5]:.2f}  odf {r[6]:.2f}/{r[7]:.2f}")


def beat_sync_aligned(x: np.ndarray, odf: np.ndarray, end: int, bpm: float, win: int) -> np.ndarray:
    """Means of the rows of `x` over consecutive beats of `bpm` in the window ending at `end`, each segment starting
    just before an onset peak of the fold (so a note played on the beat falls inside one segment)."""
    tau = 60.0 * FPS / bpm
    h = fold(odf, end, tau, win)
    phase = int(np.argmax(h)) / len(h) * tau          # ticks after the window start (mod tau) where beats fall
    lo = end - win
    start = lo + phase - 0.15 * tau
    while start < lo:
        start += tau
    nseg = int((end - start) // tau)
    out = np.zeros((nseg, x.shape[1]))
    for i in range(nseg):
        a, b = int(round(start + i * tau)), int(round(start + (i + 1) * tau))
        out[i] = x[a:b].mean(axis=0)
    return out


def source(cap: dict, name: str) -> np.ndarray:
    """The note picture used: offline bass chroma, the front end's own chroma, or the four lowest band levels."""
    if name == "bass":
        return cap["bass"].astype(float)
    if name == "chroma":
        return cap["chroma"].astype(float)
    return cap["lev"][:, 0:4].astype(float)


def parity(cap: dict, end: int, b: float, win: int = 2 * M, src: str = "bass") -> float:
    """Change of the notes across the beats of B: the weaker of the two parities against the stronger."""
    c = change(beat_sync_aligned(source(cap, src), rises(cap)["odf"], end, b, win))
    ev, od = c[0::2].mean(), c[1::2].mean()
    return float(min(ev, od) / (max(ev, od) + 1e-9))


def look_sources() -> None:
    print("parity of the note change at B while the judge says half, per note picture (median; 10 s / 5 s windows)")
    for d in load():
        cap = d["cap"]
        n = len(cap["bpm"])
        rows = []
        for end in range(2 * M, n, 60):
            if cap["half"][end]:
                b = float(cap["bpm"][end])
                rows.append([parity(cap, end, b, w, s) for s in ("bass", "chroma", "low") for w in (2 * M, M)])
        if rows:
            r = np.median(np.array(rows), axis=0)
            print(f"{d['id']} {d['name']:22s} truth {truth_bpm(d['truth']):6.1f} n {len(rows):4d}  "
                  f"bass {r[0]:.2f}/{r[1]:.2f}  chroma {r[2]:.2f}/{r[3]:.2f}  low bands {r[4]:.2f}/{r[5]:.2f}")


def bass_measures(cap: dict, end: int, b: float, win: int = 2 * M) -> list:
    x = cap["bass"].astype(float)
    odf = rises(cap)["odf"]
    seg = beat_sync_aligned(x, odf, end, b, win)
    c = change(seg)
    ev, od = c[0::2].mean(), c[1::2].mean()
    seg2 = beat_sync_aligned(x, odf, end, b / 2.0, win)
    c2 = change(seg2)
    # share of fast-beat boundaries where the bass changes clearly (1 - cos above 0.15)
    return [float(c.mean()), float(min(ev, od) / (max(ev, od) + 1e-9)), float(c2.mean() / (c.mean() + 1e-9)),
            float(np.mean(c > 0.15)), float(np.mean(c2 > 0.15))]


def look_bass() -> None:
    print("while the judge says half (10 s windows, bass chroma 45-330 Hz):")
    print("  chg = mean bass change between fast beats, par = weaker / stronger parity of that change,")
    print("  r21 = change between slow beats / between fast beats, f1 / f2 = share of fast / slow boundaries with a clear change")
    for d in load():
        cap = d["cap"]
        n = len(cap["bpm"])
        rows = []
        for end in range(2 * M, n, 60):
            if not cap["half"][end]:
                continue
            rows.append(bass_measures(cap, end, float(cap["bpm"][end])))
        if not rows:
            continue
        r = np.median(np.array(rows), axis=0)
        print(f"{d['id']} {d['name']:22s} truth {truth_bpm(d['truth']):6.1f} n {len(rows):4d}  "
              f"chg {r[0]:.3f} par {r[1]:.2f} r21 {r[2]:.2f} f1 {r[3]:.2f} f2 {r[4]:.2f}")


def est_bpm(cap: dict, veto) -> np.ndarray:
    """Reported tempo at speaker time: production's B, halved where the judge said half and the veto did not
    object; the veto is evaluated every 15 ticks on the arrival-time window and held in between."""
    n = len(cap["bpm"])
    out = cap["bpm"].astype(float).copy()
    halved = cap["half"].copy()
    last = False
    for end in range(n):
        if end % 15 == 0 and end >= 2 * M and cap["half"][end]:
            last = veto(cap, end, float(cap["bpm"][end]))
        if halved[end] and last:
            halved[end] = False
    out[halved] *= 0.5
    sp = np.full(n, np.nan)
    sp[:n - LEAD] = out[LEAD:]
    return sp


def score(veto, verbose: bool = False) -> float:
    from research.scoreboard import grade
    tot = []
    for d in load():
        tr = d["truth"]
        beats = [b for b in tr["beats"] if b["main"] and not b["no_beat"]]
        ok = np.array([b["level"] in grade.MAY_GRADE for b in beats])
        bt = np.array([b["t"] for b in beats])
        s = grade.tempo_score(np.nan_to_num(est_bpm(d["cap"], veto)), FPS, bt[ok],
                              [b["bpm"] for b, k in zip(beats, ok) if k])
        tot.append(s["right"])
        if verbose:
            print(f"    {d['id']} {d['name']:22s} right {s['right']:5.1f} double {s['double']:5.1f} half {s['half']:5.1f}")
    return float(np.mean(tot))


def replay() -> None:
    print("production (judge alone)", round(100 * score(lambda *a: False, verbose=True), 1), flush=True)
    print("veto: keep the fast tempo when the bass changes mostly on one parity of its beats (parity < thr)")
    for src in ("bass", "chroma", "low"):
        for w in (2 * M, M):
            for thr in (0.6, 0.65, 0.7, 0.75):
                v = lambda cap, end, b, thr=thr, w=w, src=src: parity(cap, end, b, w, src) < thr
                print(f"  {src:6s} win {w / FPS:4.1f} s thr {thr:.2f}: "
                      f"{100 * score(v, verbose=(src == 'bass' and w == 2 * M and thr == 0.7)):.1f}", flush=True)


def slow_veto(src: str, thr: float, tc: float):
    """Veto on a running average of the parity: updated every 15 ticks (4 times a second) while B >= 140,
    with a time constant of `tc` seconds; the veto says "really fast" when the average is under `thr`."""
    state = {"avg": None, "key": None}
    alpha = 0.25 / tc

    def veto(cap, end, b):
        if state["key"] != id(cap):
            state["avg"], state["key"] = None, id(cap)
        p = parity(cap, end, b, 2 * M, src)
        state["avg"] = p if state["avg"] is None else state["avg"] + alpha * (p - state["avg"])
        return state["avg"] < thr
    return veto


def replay_slow() -> None:
    print("veto on the parity averaged over time (time constant tc), only evaluated while the judge says half")
    for src in ("bass", "chroma"):
        for tc in (10.0, 30.0):
            for thr in (0.6, 0.65, 0.7):
                print(f"  {src:6s} tc {tc:4.0f} s thr {thr:.2f}: "
                      f"{100 * score(slow_veto(src, thr, tc), verbose=(src == 'bass' and tc == 30.0 and thr == 0.7)):.1f}",
                      flush=True)


def look() -> None:
    print("while the judge says half: median of each measure over windows every second")
    for d in load():
        cap = d["cap"]
        n = len(cap["bpm"])
        rows = []
        for end in range(M, n, 60):
            b = float(cap["bpm"][end])
            if not cap["half"][end] or b < 100:
                continue
            m = measures(cap, end, b)
            rows.append([b] + list(m.values()))
        if not rows:
            print(f"{d['id']} {d['name']:22s} truth {truth_bpm(d['truth']):6.1f}  never halved")
            continue
        r = np.array(rows)
        keys = list(measures(cap, M + 600, 150.0).keys())
        med = "  ".join(f"{k} {np.median(r[:, i + 1]):.3f}" for i, k in enumerate(keys))
        print(f"{d['id']} {d['name']:22s} truth {truth_bpm(d['truth']):6.1f} B {np.median(r[:,0]):6.1f} "
              f"halved {len(r):4d}s  {med}")


if __name__ == "__main__":
    {"capture": capture, "capture_bass": capture_bass, "look": look, "look_snare": look_snare,
     "look_bass": look_bass, "look_sources": look_sources, "replay": replay, "replay_slow": replay_slow}[sys.argv[1]]()
