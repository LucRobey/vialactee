"""
music/StyleSignal.py - The signal `style`: what kind of music is playing.

Promoted from the music lab on 2027-01-01 with the owner's approval (work_history/2027-01-01_style_in_a_row.md).
Used by MultiBandOnsetAudioAnalyzer (the main analyzer) and by every model built on it, which call `update()` once per tick.

    style   one of STYLES, None for the first 10 s of sound, and always None without the network file or without onnxruntime

How: a ready-made network (Discogs-EffNet, Music Technology Group of Barcelona, CC BY-NC-SA 4.0: not for sale) gives a value to each of
400 styles of music from 2.05 s of sound. Every 2.05 s:

    row     = log10(1 + 10000 * bands(|FFT(the last 1411 samples * Hann)|^2 * (512 / 1411)^2))      one every 16 ms, 128 to an answer
    p       = the 400 values; m = their mean over the memory: the last LONG answers, or less: it starts again after QUIET_S of silence,
              and when its last SHORT answers sound unlike the ones before them, 1 - sum_i sqrt(a_i b_i) > FAR
    share   = sum of m over the styles of a family / total           rock and roll, pop, electro with techno, other: the biggest one wins
    techno  = when electro wins and w . sqrt(m) + b > 0               learned on 80 Jamendo songs (research/analyzer_trials/style_techno.py)
    style   = changes when the new one came twice in a row, from a memory of NEED answers or more

- 80 other Jamendo songs, the style given by their artists: rock 17 of 20, electro 17, techno 16, pop 0. Pop is not recognised.
- the owner's 69 songs one after another: a new style is shown after 8 s (half of the time), 44 s (9 in 10); later without a silence between songs;
- the network file (18 MB) is not in Git: `python tools/get_style_network.py` puts it in ~/.vialactee.

Real-time (AXIOM-01, AXIOM-02): a tick makes one or two rows in fixed arrays. The network runs on a side thread; its answer is used WAIT_TICKS
later, so that a replay faster than real time gives the same result as live sound.
"""
from __future__ import annotations

import logging
import time
from concurrent.futures import Future, ThreadPoolExecutor, TimeoutError as NotReady
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)

STYLES: Tuple[str, ...] = ("rock and roll", "pop", "electro", "techno", "other")
ELECTRO, TECHNO = 2, 3
NETWORK = Path.home() / ".vialactee" / "discogs-effnet-bsdynamic-1.onnx"
RULE = Path(__file__).with_name("StyleRule.npz")     # bands (257 x 96), family of each of the 400 styles, w and b
TICK, CUT = 735, 1411                                # samples a tick, samples of a row (32 ms)
EVERY = 705.6                                        # samples between two rows: 16 ms at 44.1 kHz
PATCH = 128                                          # rows of an answer
WAIT_TICKS = 30
LONG, SHORT, NEED, FIRST = 60, 3, 4, 5               # answers
FAR = 0.55
QUIET, QUIET_ROWS = 0.05, 19                         # mean of a row, 0.3 s

_side = ThreadPoolExecutor(max_workers=1, thread_name_prefix="style")       # one for the whole program; its thread starts at the first question


@lru_cache(maxsize=2)
def _network(path: str) -> Any:
    import onnxruntime
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = 1
    return onnxruntime.InferenceSession(path, options, providers=["CPUExecutionProvider"])


def _ask(path: str, rows: np.ndarray) -> np.ndarray:
    return _network(path).run(None, {"melspectrogram": rows[None]})[0][0]


def unlike(a: np.ndarray, b: np.ndarray) -> float:
    return 1.0 - float(np.sqrt(a / a.sum()) @ np.sqrt(b / b.sum()))


class StyleSignal:
    def __init__(self, ingestion: Any, lookahead_seconds: float, network: Path = NETWORK) -> None:
        self.ingestion, self._path = ingestion, str(network)
        self.available = Path(network).is_file() and hasattr(ingestion, "latest_audio")
        self._late = round(lookahead_seconds * 60)           # ticks between hearing and the speakers
        with np.load(RULE) as z:
            self._bands, self._w, self._b = z["bands"].astype(float) * (512 / CUT) ** 2, z["w"], float(z["b"])
            self._family = np.stack([z["family"] == i for i in range(len(STYLES))]).astype(float)
        self._hann = np.hanning(CUT + 1)[:-1]
        self._cut, self._row = np.zeros(CUT), np.zeros(96)
        self._rows = np.zeros((PATCH, 96), np.float32)
        self._memory = np.zeros((LONG, 400))
        self._said = np.zeros(8, np.int64)                   # the last answers and the tick each one reaches the speakers
        self._when = np.zeros(8, np.int64)
        self.reset()

    def reset(self) -> None:
        self._ticks = self._made = self._asked = 0           # ticks heard, rows made, questions asked
        self._run, self._quiet_since = 0, False              # quiet rows in a row; a silence since the last question
        self._waiting: Optional[Future] = None
        self._kept = self._answers = self._given = 0         # answers in the memory, answers received, answers shown
        self._now, self._new, self._times = -1, -1, 0
        self._shown: Optional[str] = None

    # ---- every tick ---------------------------------------------------------------------------------------------
    def update(self, signals: Any) -> None:
        audio = self.ingestion.latest_audio if self.available else None
        if audio is not None:
            self.ingestion.latest_audio = None               # the same sound is not heard twice
            self._listen(audio)
            if self._waiting is not None and self._ticks >= self._ask_tick + WAIT_TICKS:
                self._collect()
            while self._given < self._answers and self._ticks >= self._when[self._given % 8]:
                s = self._said[self._given % 8]
                self._shown = STYLES[s] if s >= 0 else None
                self._given += 1
        signals.style = self._shown

    def _listen(self, audio: np.ndarray) -> None:
        self._ticks += 1
        heard = self._ticks * TICK
        while (self._made + 1) * EVERY <= heard:
            end = len(audio) - (heard - round((self._made + 1) * EVERY))
            np.multiply(audio[end - CUT:end], self._hann, out=self._cut)
            s = np.abs(np.fft.rfft(self._cut)[:257])
            s *= s
            np.dot(s, self._bands, out=self._row)
            self._row *= 10000.0
            np.log1p(self._row, out=self._row)
            self._row /= 2.302585092994046
            self._rows[self._made % PATCH] = self._row
            self._made += 1
            self._run = self._run + 1 if self._row.mean() < QUIET else 0
            self._quiet_since |= self._run == QUIET_ROWS
        if self._waiting is None and heard / 44100 >= (self._asked + 1) * 2.048 and self._made >= PATCH:
            self._asked += 1
            if self._run < PATCH:                            # nothing to ask about 2 s of silence
                self._ask_tick, self._ask_time, self._ask_quiet = self._ticks, time.perf_counter(), self._quiet_since
                self._waiting = _side.submit(_ask, self._path, np.roll(self._rows, -(self._made % PATCH), axis=0))
                self._quiet_since = False

    def _collect(self) -> None:
        """Take the answer. Live, half a second has passed and it is ready; a faster replay waits for it."""
        fast = time.perf_counter() - self._ask_time < 0.9 * WAIT_TICKS / 60
        if not (fast or self._waiting.done()):
            return
        try:
            p = self._waiting.result(timeout=5.0 if fast else 0.0)
        except NotReady:
            return
        except Exception as error:                           # no onnxruntime, or a file that is not the network
            logger.warning(f"(StyleSignal) no style of music: {error}")
            self.available, self._waiting, self._shown = False, None, None
            return
        self._waiting = None
        self._answer(p, self._ask_quiet)

    # ---- every 2 s ----------------------------------------------------------------------------------------------
    def _answer(self, p: np.ndarray, after_silence: bool) -> None:
        m, n = self._memory, 0 if after_silence else self._kept
        if n == LONG:
            m[:-1] = m[1:]
            n -= 1
        m[n] = p
        n += 1
        if n >= 2 * SHORT and unlike(m[n - SHORT:n].mean(0), m[:n - SHORT].mean(0)) > FAR:
            m[:SHORT] = m[n - SHORT:n].copy()
            n = SHORT
        self._kept = n
        s = self._decide(m[:n].mean(0))
        if self._answers + 1 >= FIRST:
            if self._now < 0 or s == self._now:
                self._now, self._new, self._times = s, -1, 0
            else:
                self._times = self._times + 1 if s == self._new else 1
                self._new = s
                if self._times >= 2 and n >= NEED:
                    self._now, self._new, self._times = s, -1, 0
        self._said[self._answers % 8], self._when[self._answers % 8] = self._now, self._ticks + max(0, self._late - WAIT_TICKS)
        self._answers += 1

    def _decide(self, m: np.ndarray) -> int:
        share = self._family @ m
        share[ELECTRO] += share[TECHNO]
        share[TECHNO] = 0.0
        best = int(share.argmax())
        return TECHNO if best == ELECTRO and float(self._w @ np.sqrt(m)) + self._b > 0.0 else best
