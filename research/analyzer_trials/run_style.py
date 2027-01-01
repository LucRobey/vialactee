"""What style of music is this? A ready-made network (Discogs-EffNet, Music Technology Group of Barcelona, 400 styles, learned on 3.3 million songs;
CC BY-NC-SA 4.0: not for sale) on songs, turned into the four answers the owner asked for plus "other".

    input   16 kHz, mel bands: frames of 512 samples every 256, power spectrum, 96 slaney bands to 8 kHz, log10(1 + 10000 m)
    output  every WINDOW_S: a value 0 to 1 for each of the 400 styles; the values of a family are added, then the five sums are divided by their total

The network is not in Git: https://essentia.upf.edu/models/feature-extractors/discogs-effnet/ (discogs-effnet-bsdynamic-1.onnx and .json, 18 MB)
into output/discogs_effnet/. Writes output/style/<name>.npz (p: windows x 400, t: end of each window in seconds).
    PY research/analyzer_trials/run_style.py [folder [where to write]]        (the 20 songs of the truth without a folder)"""
import json, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
MODEL, OUT = HERE / "output" / "discogs_effnet" / "discogs-effnet-bsdynamic-1", HERE / "output" / "style"
SR, FRAME, HOP, BANDS, PATCH = 16000, 512, 256, 96, 128
STYLES = 0                                                        # which output holds the 400 styles
WINDOW_S = PATCH * HOP / SR                                       # 2.05 s
FAMILIES = ("rock and roll", "pop", "electro", "techno", "other")
TECHNO = {"Techno", "Deep Techno", "Dub Techno", "Hard Techno", "Minimal Techno", "Minimal", "Schranz", "Tech Trance"}
POP_IN_ELECTRONIC = {"Dance-pop", "Synth-pop", "Disco", "Euro-Disco", "Italo-Disco", "Disco Polo", "Hi NRG", "New Wave"}
OTHER_IN_ELECTRONIC = {"Hip Hop", "Trip Hop", "Modern Classical", "Neofolk", "New Age", "Latin", "Acid Jazz", "Future Jazz", "Jazzdance", "Experimental"}


def classes():
    return json.loads(MODEL.with_suffix(".json").read_text(encoding="utf-8"))["classes"]


def family(name):
    """Fixed before looking at any answer."""
    big, small = name.split("---")
    if big == "Rock":
        return "rock and roll"
    if big == "Pop" or (big == "Funk / Soul" and small == "Disco"):
        return "pop"
    if big == "Electronic":
        return "techno" if small in TECHNO else "pop" if small in POP_IN_ELECTRONIC else "other" if small in OTHER_IN_ELECTRONIC else "electro"
    return "other"


def mel(y):
    import librosa
    w = librosa.filters.mel(sr=SR, n_fft=FRAME, n_mels=BANDS, fmax=8000.0, htk=False, norm="slaney")
    n = 1 + (len(y) - FRAME) // HOP
    k = np.arange(n)[:, None] * HOP + np.arange(FRAME)
    s = np.abs(np.fft.rfft(y[k] * np.hanning(FRAME + 1)[:-1], axis=1)) ** 2
    return np.log10(1.0 + 10000.0 * (s @ w.T)).astype(np.float32)


def session():
    import onnxruntime as ort
    o = ort.SessionOptions(); o.intra_op_num_threads = 1
    return ort.InferenceSession(str(MODEL) + ".onnx", o)


def answers(y, ses, step=PATCH):
    m = mel(y)
    starts = np.arange(0, len(m) - PATCH + 1, step)
    p = np.concatenate([ses.run(None, {"melspectrogram": m[a:a + PATCH][None]})[STYLES] for a in starts])
    return p, (starts + PATCH) * HOP / SR


def shares(p):
    """windows x 400 -> windows x 5, each row adds up to 1."""
    f = np.array([FAMILIES.index(family(c)) for c in classes()])
    s = np.stack([p[:, f == i].sum(1) for i in range(len(FAMILIES))], 1)
    return s / np.maximum(s.sum(1, keepdims=True), 1e-9)


if __name__ == "__main__":
    from common import load_audio
    from research.scoreboard.scoreboard import REPO, TRACKS
    files = {t["id"] + " " + Path(t["file"]).stem: REPO / TRACKS["audio_dir"] / t["file"] for t in TRACKS["tracks"]} if len(sys.argv) < 2 else \
        {p.stem: p for p in sorted(Path(sys.argv[1]).rglob("*")) if p.suffix.lower() in (".mp3", ".wav", ".flac", ".ogg")}
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else OUT
    out.mkdir(parents=True, exist_ok=True)
    ses, names = session(), [c.replace("---", ": ") for c in classes()]
    for name, path in files.items():
        y = np.asarray(load_audio(str(path), sr=SR, mono=True)[0]).reshape(-1)
        t0 = time.perf_counter()
        p, t = answers(y, ses)
        ms = 1000 * (time.perf_counter() - t0) / len(p)
        np.savez(out / f"{name}.npz", p=p, t=t)
        s, top = shares(p).mean(0), np.argsort(-p.mean(0))[:4]
        print(f"{name[:38]:38s} {FAMILIES[int(s.argmax())]:13s} " + " ".join(f"{v:4.0%}" for v in s) + f"  {ms:.0f} ms | " + ", ".join(f"{names[i]} {p.mean(0)[i]:.2f}" for i in top))
