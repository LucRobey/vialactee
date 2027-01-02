"""
tests/test_band_kick_signals.py
music/BandKickSignals.py: the five truth-mirrored slots the production analyzer writes itself
(band_bass, band_mid, band_high, kick, kick_present; docs/contracts/music_analyzer_contract.md section 6).

Driven here with a scripted kick stream, so the rules are checked without any audio:
the slots wait for the speakers, a kick comes out exactly look-ahead seconds after it was heard,
kick_present looks both ways, and a tick allocates nothing (AXIOM-02).
"""
import tracemalloc
import unittest

import numpy as np

from music.BandKickSignals import BandKickSignals
from music.MusicSignals import PRODUCED, MusicSignals

FPS = 60
LOOKAHEAD = 1.0
LEAD = int(LOOKAHEAD * FPS)
NB_BANDS = 32
no_beat = []          # the no_beat slot on every tick of the latest _run


QUIET = np.full(NB_BANDS, 10.0)
THUMP = QUIET.copy()
THUMP[:3] = 100.0       # the three lowest bands during a kick: loud for three ticks, then back down (it dies away)


def _run(seconds, kick_ticks, low_share=1.0, bands=None, bk=None, sig=None, confidence=1.0, held=False):
    """Feed `seconds` of ticks; a kick of the stream is one tick at 1.0. Returns the slots seen on every tick.

    Without `bands`, the lowest bands thump for three ticks at each kick and fall back (a kick drum); with held=True
    they stay up after the first kick (a bass note that keeps sounding)."""
    bk = bk or BandKickSignals(NB_BANDS, LOOKAHEAD)
    sig = sig or MusicSignals()
    seen = []
    no_beat.clear()
    first = min(kick_ticks) if kick_ticks else 10 ** 9
    for k in range(int(seconds * FPS)):
        y = 1.0 if k in kick_ticks else 0.0
        if bands is not None:
            b = bands
        elif held:
            b = THUMP if k >= first else QUIET
        else:
            b = THUMP if any(k - j in (0, 1, 2) for j in kick_ticks) else QUIET
        bk.update(k / FPS, 1.0 / FPS, b, y, low_share * y, sig, confidence(k / FPS) if callable(confidence) else confidence)
        seen.append((sig.kick, sig.kick_present, sig.band_bass, sig.band_mid, sig.band_high))
        no_beat.append(sig.no_beat)
    return bk, sig, seen


class TestBandKickSignals(unittest.TestCase):
    def test_it_writes_exactly_the_produced_slots(self):
        _, sig, _ = _run(3.0, {30, 60, 90})
        filled = tuple(name for name, value in sig.as_dict().items() if value is not None)
        self.assertEqual(filled, tuple(n for n in MusicSignals.__slots__ if n in PRODUCED and n not in ("brightness", "loudness", "fullness", "kick_level", "beat_strength", "band_sub", "drums_level", "breakdown", "bass_level", "other_level", "vocal_present", "drums_present", "snare", "hat", "bass_present", "chord", "vocal_level", "other_present", "layers", "riser", "beats_per_bar", "section_change", "style", "bar_position")))      # those have their own files

    def test_slots_wait_until_the_music_reaches_the_speakers(self):
        _, _, seen = _run(3.0, {30})
        for k in range(LEAD - 1):
            self.assertEqual(seen[k], (None, None, None, None, None), f"tick {k}")
        self.assertIsNotNone(seen[LEAD + 2][2])

    def test_a_kick_comes_out_lookahead_seconds_after_it_was_heard(self):
        kicks = set(range(60, 360, 30))                                  # every half second from 1.0 s to 5.5 s
        _, _, seen = _run(8.0, kicks)
        out = [k for k, s in enumerate(seen) if s[0]]
        self.assertEqual(len(out), len(kicks))
        for heard, played in zip(sorted(kicks), out):
            self.assertLessEqual(abs(played - (heard + LEAD)), 1, f"kick heard at tick {heard} came out at {played}")
        for k in out:
            self.assertTrue(0.0 < seen[k][0] <= 1.0)

    def test_levels_and_kicks_come_out_on_the_tick_closest_to_the_lookahead(self):
        # each tick carries its own bass level; the rounding of the clock must not make it come out a tick late
        bk, sig, lookahead = BandKickSignals(NB_BANDS, 5.0), MusicSignals(), 5.0
        lead, heard, late = int(lookahead * FPS), [], []
        kicks = set(range(330, 700, 37))
        played = []
        for k in range(1200):
            b = THUMP.copy() if any(k - j in (0, 1, 2) for j in kicks) else QUIET.copy()
            b[:3] += (k * 7) % 11                                        # neighbouring ticks never read the same
            y = 1.0 if k in kicks else 0.0
            bk.update(k / FPS, 1.0 / FPS, b, y, y, sig)
            heard.append(float(bk._ring_v[(bk._ring_w - 1) % bk._cap, 0]))
            if k >= lead and sig.band_bass != heard[k - lead]:
                late.append(k)
            if sig.kick:
                played.append(k)
        self.assertEqual(late, [], f"{len(late)} ticks do not play the level heard {lead} ticks before")
        self.assertEqual(played, [j + lead for j in sorted(kicks)])

    def test_uneven_ticks_come_out_at_the_lookahead_on_average(self):
        bk, sig, now, ages = BandKickSignals(NB_BANDS, LOOKAHEAD), MusicSignals(), 0.0, []
        for k in range(600):
            dt = (0.012, 0.021, 0.017, 0.015)[k % 4]
            now += dt
            bk.update(now, dt, QUIET, 0.0, 0.0, sig)
            if now > 2 * LOOKAHEAD:
                ages.append(now - float(bk._ring_t[(bk._ring_r - 1) % bk._cap]))   # age of the entry written last
        self.assertLess(abs(float(np.mean(ages)) - LOOKAHEAD), 0.003)    # "at least look-ahead old" gives half a tick more

    def test_kick_present_needs_a_kick_before_and_after(self):
        kicks = set(range(60, 360, 30))                                  # heard 1.0 s to 5.5 s, played 2.0 s to 6.5 s
        _, _, seen = _run(12.0, kicks)
        at = lambda speaker_seconds: seen[int(speaker_seconds * FPS)][1]
        self.assertIs(at(4.0), True)                                     # in the middle of the stretch
        self.assertIs(at(6.6), False)                                    # just after the last kick: none is coming
        self.assertIs(at(10.0), False)

    def test_no_beat_waits_for_the_speakers_then_needs_no_kick_and_an_unsure_tempo(self):
        kicks = set(range(240, 480, 30))                                 # kicks heard from 4.0 s to 7.5 s, played 5.0 s to 8.5 s
        unsure = lambda t: 0.2                                           # the tempo judge is unsure all along
        _run(14.0, kicks, confidence=unsure)
        at = lambda speaker_seconds: no_beat[int(speaker_seconds * FPS)]
        self.assertTrue(all(v is None for v in no_beat[:LEAD - 1]))      # nothing has reached the speakers yet
        self.assertIs(at(2.0), True)                                     # no kick around, judge unsure
        self.assertIs(at(6.5), False)                                    # kicks before and after
        self.assertIs(at(12.0), True)                                    # the kick is gone again

    def test_no_beat_stays_off_while_the_tempo_judge_is_sure_and_the_low_end_is_hit(self):
        # no kick found, but a sure tempo and a low end that is hit every half second and dies away
        pulsing = [QUIET.copy() for _ in range(30)]
        for j in range(30):
            pulsing[j][:3] = 10.0 + 90.0 * max(0.0, 1.0 - j / 6.0)
        bk, sig = BandKickSignals(NB_BANDS, LOOKAHEAD), MusicSignals()
        said = []
        for k in range(8 * FPS):
            bk.update(k / FPS, 1.0 / FPS, pulsing[k % 30], 0.0, 0.0, sig, 0.9)
            said.append(sig.no_beat)
        self.assertFalse(any(v for v in said if v is not None))
        self.assertIs(said[-1], False)

    def test_no_beat_with_a_sure_judge_when_the_low_end_is_held(self):
        _run(8.0, set(), confidence=0.9)                                 # no kick, a sure tempo, a low end without attack
        self.assertIs(no_beat[-1], True)

    def test_a_peak_without_low_band_is_not_a_kick(self):
        _, _, seen = _run(5.0, set(range(60, 240, 30)), low_share=0.05)
        self.assertEqual(sum(1 for s in seen if s[0]), 0)

    def test_a_peak_whose_low_end_keeps_sounding_is_not_a_kick(self):
        _, _, seen = _run(6.0, set(range(60, 240, 30)), held=True)      # a bass note held under every peak
        self.assertEqual(sum(1 for s in seen if s[0]), 0)

    def test_a_kick_whose_low_end_dies_away_is_kept_with_its_time(self):
        kicks = set(range(60, 240, 30))
        _, _, seen = _run(6.0, kicks)
        out = [k for k, s in enumerate(seen) if s[0]]
        self.assertEqual(len(out), len(kicks))
        self.assertTrue(all(abs(o - (h + LEAD)) <= 1 for o, h in zip(out, sorted(kicks))))

    def test_levels_stay_between_zero_and_one_and_fall_when_the_music_gets_quieter(self):
        bk, sig, loud = _run(3.0, set(), bands=np.full(NB_BANDS, 1000.0))
        _, _, quiet = _run(3.0, set(), bands=np.full(NB_BANDS, 1.0), bk=bk, sig=sig)
        for s in loud + quiet:
            for level in s[2:]:
                if level is not None:
                    self.assertTrue(0.0 <= level <= 1.0)
        for i in (2, 3, 4):
            self.assertGreater(loud[-1][i], quiet[-1][i] + 0.3)

    def test_reset_forgets_everything(self):
        bk, sig, _ = _run(4.0, set(range(60, 240, 30)))
        bk.reset()
        sig.clear()
        _, _, seen = _run(0.5, set(), bk=bk, sig=sig)
        self.assertTrue(all(s == (None, None, None, None, None) for s in seen))

    def test_axiom_02_a_tick_allocates_nothing(self):
        bk, sig, _ = _run(4.0, set(range(60, 240, 30)))                  # steady state: the delay line is full
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        for k in range(240, 540):
            y = 1.0 if k % 30 == 0 else 0.0
            bk.update(k / FPS, 1.0 / FPS, THUMP if k % 30 in (0, 1, 2) else QUIET, y, y, sig)   # kicks confirmed too
        after = tracemalloc.take_snapshot()
        tracemalloc.stop()
        stats = [s for s in after.compare_to(before, "lineno") if s.traceback[0].filename.endswith(("BandKickSignals.py", "LowAttackShare.py"))]
        grown = sum(s.size_diff for s in stats if s.size_diff > 0)
        # a few float objects are swapped for new ones of the same size; an array per tick would be kilobytes
        self.assertLess(grown, 512, "\n".join(str(s) for s in stats))


if __name__ == "__main__":
    unittest.main()
