"""Tests of the lab mode Christmas_street_mode (prototype): the canes climb on the heard kick, the garland swaps on the
beat, nothing freezes without them, and the flash limit holds on made-up fast hits.

The mode is drawn on the whole installation (one copy per segment, as the lab does) with made-up signals.
"""
import unittest

import numpy as np

from research.choreography.candidates.Christmas_street_mode import STRIPE_LEDS, Christmas_street_mode
from research.choreography.layout import load_layout
from research.choreography.profile import FLASH_LIMIT, flashes_per_second, light

FPS = 60.0
LAYOUT = load_layout()
SEG = {s.seg_id: slice(s.offset, s.offset + s.size) for s in LAYOUT.segments}


class _Signals:
    kick, kick_present, no_beat = 0.0, True, False


class _NoSignals:
    kick = kick_present = no_beat = None


class _Context:
    energy, beat_trust, salience, is_silent = 0.6, 1.0, 1.0, False


class _Listener:
    def __init__(self, signals) -> None:
        self.signals = signals
        self.dt = 1.0 / FPS
        self.context = _Context()
        self.band_flux = np.zeros(16)
        self.beat_count = 0


def _draw(script, seconds, signals=None):
    """Frames of the whole installation and the modes; `script(i, listener)` sets what is heard on frame i."""
    listener = _Listener(signals or _Signals())
    modes, buffers = [], []
    for seg in LAYOUT.segments:
        rgb = np.zeros((seg.size, 3), dtype=np.int32)
        mode = Christmas_street_mode("Christmas_street_mode", seg.name, listener, None, list(range(seg.size)), rgb,
                                     {"tags": seg.tags, "orientation": seg.orientation})
        mode.start()
        modes.append(mode)
        buffers.append(rgb)
    frames = np.zeros((int(seconds * FPS), LAYOUT.total, 3), dtype=np.uint8)
    for i in range(len(frames)):
        script(i, listener)
        for seg, mode, rgb in zip(LAYOUT.segments, modes, buffers):
            mode.run()
            frames[i, seg.offset : seg.offset + seg.size] = rgb
    return frames


def _kicks(period, strength=1.0):
    def script(i, li):
        li.signals.kick = strength if i % period == 0 else 0.0
    return script


def _changed(frames, seg):
    """Frames on which a segment differs from the frame before."""
    f = frames[:, SEG[seg]].astype(int)
    return [i for i in range(1, len(f)) if np.abs(f[i] - f[i - 1]).max() > 8]


class TestCanes(unittest.TestCase):
    def test_a_kick_moves_the_canes_on_its_own_frame_and_only_a_kick_does(self):
        frames = _draw(lambda i, li: setattr(li.signals, "kick", 1.0 if i == 60 else 0.0), 2.0)
        for seg in ("v2", "v3"):
            changed = _changed(frames, seg)
            self.assertEqual(changed[0], 60)
            self.assertLess(changed[-1], 60 + FPS)

    def test_one_kick_swaps_red_and_white_and_climbs(self):
        frames = _draw(lambda i, li: setattr(li.signals, "kick", 1.0 if i == 60 else 0.0), 2.0)
        white = frames[:, SEG["v2"], 1] > 40                 # green is only in the white stripes
        self.assertGreater(np.mean(white[59] != white[-1]), 0.85)
        # six frames into the climb the old picture, moved up by 1 to P/2 LEDs, fits better than moved down
        def fit(k):
            return np.mean(white[59][24:-24] == np.roll(white[62], -k)[24:-24])
        half = STRIPE_LEDS // 2
        self.assertGreater(max(fit(k) for k in range(1, half)), max(fit(-k) for k in range(1, half // 2)))

    def test_the_white_jumps_on_the_kick(self):
        frames = _draw(lambda i, li: setattr(li.signals, "kick", 1.0 if i == 60 else 0.0), 2.0)
        peak = frames[:, SEG["v2"], 1].max(axis=1)
        self.assertLess(peak[59], 100)
        self.assertGreater(peak[60], 200)

    def test_the_two_canes_agree(self):
        frames = _draw(_kicks(31), 4.0)
        np.testing.assert_array_equal(frames[:, SEG["v2"]], frames[:, SEG["v3"]])

    def test_note_attacks_move_the_canes_when_the_kick_is_away_or_unknown(self):
        def attacks(i, li):
            li.band_flux.fill(5.0 if i % 40 == 0 else 0.0)
            li.signals.kick_present = False if isinstance(li.signals, _Signals) else None
        for signals in (_Signals(), _NoSignals()):
            self.assertGreater(len(_changed(_draw(attacks, 3.0, signals), "v2")), 10)

    def test_note_attacks_do_not_move_the_canes_while_the_kick_is_here(self):
        frames = _draw(lambda i, li: li.band_flux.fill(5.0 if i % 40 == 0 else 0.0), 3.0)
        self.assertEqual(_changed(frames, "v2"), [])


class TestGarland(unittest.TestCase):
    def test_each_beat_swaps_the_bulbs(self):
        def beats(i, li):
            li.beat_count = i // 30
        frames = _draw(beats, 3.0)
        lit = frames[:, SEG["h00"]].max(axis=2) > 60
        a, b, c = lit[25], lit[55], lit[85]
        self.assertFalse(np.any(a & b))
        np.testing.assert_array_equal(a, c)

    def test_it_keeps_swapping_without_a_beat(self):
        def lost(i, li):
            li.signals.no_beat = True
            li.context.beat_trust = 0.0
        self.assertGreater(len(_changed(_draw(lost, 6.0), "h20")), 5)


class TestRest(unittest.TestCase):
    def test_trees_and_bells_are_not_there_yet(self):
        frames = _draw(_kicks(30), 2.0)
        for seg in ("v1", "v4", "h10", "h11", "h31", "h32"):
            self.assertEqual(int(frames[:, SEG[seg]].max()), 0)

    def test_silence_fades_to_black(self):
        def script(i, li):
            li.context.is_silent = i > 60
        self.assertEqual(int(_draw(script, 4.0)[-1].max()), 0)

    def test_fast_hits_stay_within_three_flashes_a_second(self):
        alt = 1.0 - LAYOUT.xy[:, 1] / 245.0
        rng = np.random.default_rng(7)
        scripts = [_kicks(p) for p in (3, 5, 7, 9, 13, 20, 21, 22)]
        for _ in range(10):
            hits = set(np.cumsum(rng.integers(2, 40, size=200)).tolist())
            scripts.append(lambda i, li, h=hits: setattr(li.signals, "kick", 1.0 if i in h else 0.0))
        for script in scripts:
            emitted = light(_draw(script, 5.0))
            for zone in (alt >= 0, alt < 1 / 3, (alt >= 1 / 3) & (alt <= 2 / 3), alt > 2 / 3):
                self.assertLessEqual(flashes_per_second(emitted[:, zone].mean(axis=1), FPS), FLASH_LIMIT)


if __name__ == "__main__":
    unittest.main()
