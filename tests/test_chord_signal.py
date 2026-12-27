"""music/ChordSignal.py and the `semitone_bands` of music/AudioIngestion.py, the `chord` slot (contract section 6): real tones give the right chord
and move with it, None until the speakers play, a bad frame and a reset leave nothing behind, no array per tick (AXIOM-02). How well it follows
music is measured on the 20 songs (research/scoreboard)."""
import tracemalloc
import unittest
from types import SimpleNamespace

import numpy as np

from music.ChordSignal import CHORDS, SEMITONES, ChordSignal
from music.MusicSignals import MusicSignals

E_MAJOR, E_MINOR = (0, 12, 16, 19, 24, 28, 31, 36), (0, 12, 15, 19, 24, 27, 31, 36)      # semitones above E1, the bass included


def bands(notes, shift=0):
    out = np.full(SEMITONES, 0.5)
    out[[n + shift for n in notes]] = 60.0
    return out


def play(signal, start, frames, playing=True):
    out = []
    for i, frame in enumerate(frames):
        record = MusicSignals()
        record.loudness = 0.5 if playing else None
        signal.ingestion.semitone_bands = frame
        signal.update(start + i / 60.0, 1.0 / 60.0, record)
        out.append(record.chord)
    return out


def make(lookahead=0.0):
    return ChordSignal(SimpleNamespace(semitone_bands=np.zeros(SEMITONES)), lookahead)


class TestChordSignal(unittest.TestCase):
    def test_a_chord_is_named_and_moves_with_the_music(self):
        self.assertEqual(len(set(CHORDS)), 25)
        for shift, name in ((0, "E"), (1, "F"), (5, "A"), (11, "D#")):
            self.assertEqual(play(make(), 0.0, [bands(E_MAJOR, shift)] * 300)[-1], name)
            self.assertEqual(play(make(), 0.0, [bands(E_MINOR, shift)] * 300)[-1], name + ":min")

    def test_none_until_the_speakers_play_and_without_the_bands(self):
        self.assertEqual(set(play(make(), 0.0, [bands(E_MAJOR)] * 60, playing=False)), {None})
        signal, record = ChordSignal(SimpleNamespace(), 0.0), MusicSignals()
        record.loudness = 0.5
        signal.update(0.0, 1.0 / 60.0, record)
        self.assertIsNone(record.chord)

    def test_with_a_look_ahead_the_answer_waits(self):
        said = play(make(1.0), 0.0, [bands(E_MAJOR)] * 300)
        self.assertEqual(set(said[:40]), {None})
        self.assertEqual(said[-1], "E")

    def test_a_bad_frame_and_a_reset_leave_nothing_behind(self):
        frames, signal = [bands(E_MAJOR)] * 200, make()
        first = play(signal, 0.0, frames)
        play(signal, 10.0, [np.full(SEMITONES, np.nan)] * 5 + [bands(E_MINOR, 3)] * 100)
        self.assertTrue(np.isfinite(signal.scores).all())
        signal.reset()
        self.assertEqual(play(signal, 0.0, frames), first)

    def test_the_front_end_puts_a_tone_in_its_semitone(self):
        from music.AudioIngestion import AudioIngestion

        front = AudioIngestion.__new__(AudioIngestion)
        freqs = np.fft.rfftfreq(4096, 1.0 / 44100.0)
        matrix = front._build_semitone_matrix(freqs)
        self.assertEqual(matrix.shape, (SEMITONES, len(freqs)))
        for band in (24, 41, 60):                                   # E3, A4, E6
            tone = np.sin(2 * np.pi * 440.0 * 2.0 ** ((band - 41) / 12.0) * np.arange(4096) / 44100.0) * np.hanning(4096)
            self.assertEqual(int(np.argmax(matrix @ np.abs(np.fft.rfft(tone)))), band)

    def test_no_array_per_tick(self):
        signal = make(1.0)
        play(signal, 0.0, [bands(E_MAJOR)] * 300)
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        play(signal, 5.0, [bands(E_MAJOR)] * 300)
        grown = sum(d.size_diff for d in tracemalloc.take_snapshot().compare_to(before, "filename") if "ChordSignal.py" in d.traceback[0].filename)
        tracemalloc.stop()
        self.assertLess(grown, 4096)


if __name__ == "__main__":
    unittest.main()
