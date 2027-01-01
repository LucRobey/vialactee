"""The style network of run_style.py heard the way the live analyzer hears: 44.1 kHz, one tick every 735 samples, nothing from the future.

The network wants 32 ms of sound every 16 ms at 16 kHz. A tick has its last 1411 samples at 44.1 kHz, which are 32 ms too, so its spectrum has the same
31.25 Hz steps and no change of rate is needed: only the first 257 frequencies are used. Rows end every 705.6 samples (16 ms): a tick makes the one or two
rows that ended since the tick before. (Reading rows made once a tick at 16 ms by interpolation blurs them: likeness 0.94 with the lab instead of 1.00.)

    row    = log10(1 + 10000 * bands(|FFT(1411 samples * Hann)|^2 * (512 / 1411)^2))           each 16 ms
    patch  = the last 128 rows at 16 ms (2.05 s)  ->  400 values                                 every STEP_S
PY research/analyzer_trials/live_style.py [songs]      compares it with run_style.py and times it"""
import json, sys, time
from pathlib import Path
import numpy as np
from run_style import BANDS, FRAME, HOP, PATCH, SR, STYLES, session

RATE, TICK, CUT = 44100, 735, 1411
EVERY = RATE * HOP / SR                                           # 705.6 samples between two rows
STEP_S = PATCH * HOP / SR


class LiveEar:
    """listen() once per tick with the last samples heard; answer() gives the 400 values of the last 2 s."""

    def __init__(self, ses):
        import librosa
        self.ses = ses
        self.w = librosa.filters.mel(sr=SR, n_fft=FRAME, n_mels=BANDS, fmax=8000.0, htk=False, norm="slaney").T * (FRAME / CUT) ** 2
        self.hann = np.hanning(CUT + 1)[:-1]
        self.rows, self.n, self.heard = np.zeros((PATCH, BANDS), np.float32), 0, 0

    def listen(self, last, new=TICK):
        """last: the latest samples, `new` of them never seen before."""
        self.heard += new
        while (self.n + 1) * EVERY <= self.heard:
            end = len(last) - (self.heard - round((self.n + 1) * EVERY))
            s = np.abs(np.fft.rfft(last[end - CUT:end] * self.hann)[:FRAME // 2 + 1]) ** 2
            self.rows[self.n % PATCH] = np.log10(1.0 + 10000.0 * (s @ self.w))
            self.n += 1

    def answer(self):
        return self.ses.run(None, {"melspectrogram": np.roll(self.rows, -(self.n % PATCH), axis=0)[None]})[STYLES][0]


def song(y, ses, clock=None):
    """Whole song -> (windows x 400)."""
    ear, out, yp, due = LiveEar(ses), [], np.concatenate([np.zeros(4096), y]), STEP_S
    for k in range(1, len(y) // TICK + 1):
        t0 = time.perf_counter(); ear.listen(yp[k * TICK:k * TICK + 4096]); t1 = time.perf_counter()
        if clock is not None: clock[0].append(t1 - t0)
        if k * TICK / RATE >= due and ear.n >= PATCH:
            out.append(ear.answer()); due += STEP_S
            if clock is not None: clock[1].append(time.perf_counter() - t1)
    return np.stack(out)


if __name__ == "__main__":
    from common import load_audio
    from run_style import HERE, shares
    D = HERE / "output" / "style_songs"; (D / "live").mkdir(exist_ok=True)
    L = json.loads((D / "list.json").read_text(encoding="utf-8")); n = int(sys.argv[1]) if len(sys.argv) > 1 else len(L)
    ses, clock, r, same = session(), ([], []), [], []
    for s in L[::max(1, len(L) // n)]:
        name = f"{s['style']} {s['track']}"
        y = np.asarray(load_audio(str(D / f"{name}.mp3"), sr=RATE, mono=True)[0]).reshape(-1)
        p = song(y, ses, clock); np.savez(D / "live" / f"{name}.npz", p=p); q = np.load(D / "answers" / f"{name}.npz")["p"]
        a, b = p.mean(0), q.mean(0); r.append(np.corrcoef(np.sqrt(a), np.sqrt(b))[0, 1]); same.append(shares(a[None]).argmax() == shares(b[None]).argmax())
    print(len(r), "songs; likeness of the 400 values with the lab's: median %.3f lowest %.3f; same group %d" % (np.median(r), min(r), sum(same)))
    print("a tick %.0f us (99%%: %.0f), an answer %.1f ms (99%%: %.1f) every %.2f s" % (1e6 * np.median(clock[0]), 1e6 * np.percentile(clock[0], 99), 1e3 * np.median(clock[1]), 1e3 * np.percentile(clock[1], 99), STEP_S))
