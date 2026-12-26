"""
Unit tests for the Oracle Anticipation Flywheel AudioAnalyzer,
StructuralNoveltyDetector, and RhythmConfig.
"""
import unittest
import numpy as np
import time

from music.RhythmConfig import RhythmConfig
from music.StructuralNoveltyDetector import StructuralNoveltyDetector
from music.AudioAnalyzer import (
    AudioAnalyzer,
    FastTemplateBank,
    bpm_to_class,
    class_to_bpm_candidates,
    tempo_class_distance,
    harmonic_alignment,
    class_based_phase_sweep,
    evaluate_specific_bpms,
)
from music.AudioIngestion import AudioIngestion
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
from music.Listener import Listener


class TestRhythmConfig(unittest.TestCase):
    def test_default_config_values(self):
        cfg = RhythmConfig()
        self.assertAlmostEqual(cfg.high_confidence_threshold, 0.30)
        self.assertAlmostEqual(cfg.moderate_confidence_threshold, 0.15)
        self.assertAlmostEqual(cfg.high_snap_ratio, 0.50)
        self.assertAlmostEqual(cfg.moderate_snap_ratio, 0.15)
        self.assertAlmostEqual(cfg.sweep_interval, 0.2)
        self.assertAlmostEqual(cfg.bpm_min, 40.0)
        self.assertAlmostEqual(cfg.bpm_max, 220.0)
        self.assertAlmostEqual(cfg.section_novelty_asserved_th, 0.8)
        self.assertAlmostEqual(cfg.structural_cooldown_seconds, 20.0)


class TestStructuralNoveltyDetector(unittest.TestCase):
    def setUp(self):
        self.cfg = RhythmConfig()
        self.detector = StructuralNoveltyDetector(nb_fft_bands=8, config=self.cfg)

    def test_initial_state(self):
        self.assertFalse(self.detector.is_song_change)
        self.assertFalse(self.detector.is_verse_chorus_change)
        self.assertEqual(len(self.detector.stm_timbre), 8)
        self.assertEqual(len(self.detector.ltm_timbre), 8)

    def test_constant_input_stability(self):
        timbre = np.ones(8) / 8.0
        power = 50.0
        # Warm up STM and LTM filters past the LTM convergence window
        for i in range(4000):
            self.detector.update(
                current_timbre=timbre,
                current_power=power,
                current_time=i * (1.0 / 60.0),
                dt=1.0 / 60.0,
                fps_ratio=1.0
            )
        self.assertFalse(self.detector.is_song_change)
        self.assertAlmostEqual(self.detector.combined_novelty, 0.0, places=2)

    def test_silence_detection(self):
        dt = 1.0 / 60.0
        timbre = np.zeros(8)
        power = 1.0  # below silence threshold 5.0
        
        song_change_fired = False
        # Feed enough silence frames to exceed threshold (1 s = 60 frames)
        for i in range(120):
            current_time = i * dt
            self.detector.update(
                current_timbre=timbre,
                current_power=power,
                current_time=current_time,
                dt=dt,
                fps_ratio=1.0
            )
            if self.detector.is_song_change:
                song_change_fired = True
                
        self.assertTrue(song_change_fired)
        self.assertEqual(len(self.detector.song_changes_times), 1)

    def _play(self, band, seconds, start, **more):
        """One loud band. Returns the times of the new songs and of the new parts."""
        timbre, songs, parts = np.zeros(8), [], []
        timbre[band] = 1.0
        for i in range(int(seconds * 60)):
            t = start + i / 60.0
            self.detector.update(timbre, more.get("power", 50.0), t, 1 / 60.0, 1.0, more.get("sound_db", -20.0))
            songs += [t] if self.detector.is_song_change else []
            parts += [t] if self.detector.is_verse_chorus_change else []
        return songs, parts

    def test_a_contrast_is_a_new_part_and_not_a_new_song(self):
        self.assertEqual(self._play(0, 60, 0.0)[0], [])
        songs, parts = self._play(5, 30, 60.0)
        self.assertEqual(songs, [])
        self.assertEqual(len(parts), 1)
        self.assertLess(parts[0] - 60.0, 2.0)

    def test_one_long_silence_is_one_new_song(self):
        self._play(0, 60, 0.0)
        songs, _ = self._play(0, 60, 60.0, sound_db=-90.0)     # the level decides, whatever the power says
        self.assertEqual(len(songs), 1)
        self.assertAlmostEqual(songs[0], 61.0, delta=0.05)
        songs, _ = self._play(5, 15, 120.0)                    # the next song starts
        self.assertEqual(songs, [])


class TestHarmonicMath(unittest.TestCase):
    def test_bpm_to_class(self):
        self.assertAlmostEqual(bpm_to_class(60.0), 0.0, places=5)
        self.assertAlmostEqual(bpm_to_class(120.0), 0.0, places=5)
        self.assertAlmostEqual(bpm_to_class(240.0), 0.0, places=5)
        self.assertAlmostEqual(bpm_to_class(90.0), float(np.log2(1.5)), places=5)

    def test_class_to_bpm_candidates(self):
        candidates = class_to_bpm_candidates(0.0)
        expected = [30.0, 45.0, 60.0, 90.0, 120.0]
        for c, e in zip(candidates, expected):
            self.assertAlmostEqual(c, e, places=4)

    def test_tempo_class_distance(self):
        self.assertAlmostEqual(tempo_class_distance(0.1, 0.2), 0.1, places=5)
        self.assertAlmostEqual(tempo_class_distance(0.05, 0.95), 0.1, places=5)

    def test_harmonic_alignment(self):
        min_d, aligned = harmonic_alignment(0.0, 0.0)
        self.assertAlmostEqual(min_d, 0.0, places=5)
        self.assertAlmostEqual(aligned, 0.0, places=5)
        
        fifth_class = float(np.log2(1.5))
        min_d, aligned = harmonic_alignment(fifth_class, 0.0)
        self.assertAlmostEqual(min_d, 0.0, places=5)


class TestTemplateBank(unittest.TestCase):
    def test_template_bank_generation(self):
        bank = FastTemplateBank(odf_fps=60.0, odf_size=300)
        t_120 = bank.get_template(120.0)
        self.assertEqual(t_120.shape, (30, 300))
        
        for row in t_120:
            self.assertAlmostEqual(float(np.mean(row)), 0.0, places=3)
            self.assertAlmostEqual(float(np.sum(row**2)), 1.0, places=3)

        # Backwards compatibility check
        legacy_bank = FastTemplateBank(btrack_fps=60.0, odf_size=300)
        self.assertEqual(legacy_bank.odf_fps, 60.0)
        self.assertEqual(legacy_bank.btrack_fps, 60.0)


class TestAudioAnalyzerIntegration(unittest.TestCase):
    def setUp(self):
        self.infos = {
            "startServer": False,
            "useMicrophone": False,
            "HARDWARE_MODE": "simulation",
            "onRaspberry": False,
            "fakeDelay": 5.0,
            "analyzer_model": "AudioAnalyzer",
        }
        self.listener = Listener(self.infos, analyzer_class=AudioAnalyzer)
        self.analyzer = self.listener.analyzer

    def test_initialization(self):
        self.assertEqual(self.analyzer.odf_buffer_size, 300)
        self.assertAlmostEqual(self.analyzer.bpm, 120.0)
        self.assertEqual(self.analyzer.beat_count, 0)
        self.assertAlmostEqual(self.analyzer.speaker_phase, 0.0)
        self.assertFalse(self.listener.is_beat)
        self.assertIsNotNone(self.analyzer.novelty_detector)
        self.assertIsNotNone(self.analyzer.config)

    def test_delegation_properties(self):
        self.assertFalse(self.analyzer.is_song_change)
        self.assertFalse(self.analyzer.is_verse_chorus_change)
        self.assertAlmostEqual(self.analyzer.asserved_novelty, 0.0)
        self.assertEqual(self.analyzer.silence_frames, 0)

    def test_synthetic_pulse_tracking(self):
        fps = 60.0
        dt = 1.0 / fps
        fps_ratio = 1.0
        
        for frame in range(400):
            current_time = frame * dt
            self.listener.ingestion.fft_band_values.fill(0.0)
            if frame % 30 == 0:
                self.listener.ingestion.fft_band_values[:4] = [200.0, 150.0, 10.0, 5.0]
            else:
                self.listener.ingestion.fft_band_values[:2] = [2.0, 1.0]
                
            self.analyzer.detect_band_peaks(current_time, dt, fps_ratio)
            
        self.assertGreater(self.analyzer.confidence_score, 0.20)
        self.assertAlmostEqual(self.analyzer.bpm, 120.0, delta=5.0)
        self.assertGreater(self.analyzer.beat_count, 5)

    def test_dropped_beat_detection(self):
        fps = 60.0
        dt = 1.0 / fps
        fps_ratio = 1.0
        
        for frame in range(300):
            current_time = frame * dt
            self.listener.ingestion.fft_band_values.fill(0.0)
            if frame % 30 == 0:
                self.listener.ingestion.fft_band_values[:4] = [200.0, 150.0, 10.0, 5.0]
            else:
                self.listener.ingestion.fft_band_values[:2] = [2.0, 1.0]
            self.analyzer.detect_band_peaks(current_time, dt, fps_ratio)

        initial_beats = self.analyzer.beat_count
        for frame in range(300, 420):
            current_time = frame * dt
            self.listener.ingestion.fft_band_values.fill(0.0)
            self.analyzer.detect_band_peaks(current_time, dt, fps_ratio)
            
        self.assertGreater(self.analyzer.beat_count, initial_beats)


class TestMultiBandOnsetAudioAnalyzerIntegration(unittest.TestCase):
    def setUp(self):
        self.infos = {
            "startServer": False,
            "useMicrophone": False,
            "HARDWARE_MODE": "simulation",
            "onRaspberry": False,
            "fakeDelay": 5.0,
            "analyzer_model": "MultiBandOnsetAudioAnalyzer",
        }
        self.listener = Listener(self.infos)
        self.analyzer = self.listener.analyzer

    def test_initialization(self):
        self.assertIsInstance(self.analyzer, MultiBandOnsetAudioAnalyzer)
        self.assertEqual(self.analyzer.nb_bands, 32)
        self.assertAlmostEqual(self.analyzer.bpm, 120.0)
        self.assertEqual(self.analyzer.beat_count, 0)
        self.assertAlmostEqual(self.analyzer.speaker_phase, 0.0)
        self.assertFalse(self.listener.is_beat)
        self.assertIsNotNone(self.analyzer.novelty_detector)
        self.assertIsNotNone(self.analyzer.config)

    def test_delegation_properties(self):
        self.assertFalse(self.analyzer.is_song_change)
        self.assertFalse(self.analyzer.is_verse_chorus_change)
        self.assertAlmostEqual(self.analyzer.asserved_novelty, 0.0)
        self.assertEqual(self.analyzer.silence_frames, 0)
        self.assertIsInstance(self.analyzer.song_changes_times, list)
        self.assertIsInstance(self.analyzer.structural_changes_times, list)

    def test_dual_resolution_ingestion_parity(self):
        # AudioIngestion should expose both 16-band for visual modes and 32-band for MultiBand analyzer
        self.assertEqual(len(self.listener.ingestion.fft_band_values), 16)
        self.assertEqual(len(self.listener.ingestion.multiband_fft_values), 32)
        self.assertEqual(len(self.listener.fft_band_values), 16)

    def test_synthetic_pulse_tracking(self):
        fps = 60.0
        dt = 1.0 / fps
        fps_ratio = 1.0
        
        for frame in range(400):
            current_time = frame * dt
            if frame % 30 == 0:
                self.listener.ingestion.multiband_fft_values.fill(0.0)
                self.listener.ingestion.multiband_fft_values[0:3] = [200.0, 150.0, 100.0]
            else:
                self.listener.ingestion.multiband_fft_values.fill(0.0)
                self.listener.ingestion.multiband_fft_values[0:3] = [2.0, 1.0, 0.5]
                
            self.analyzer.detect_band_peaks(current_time, dt, fps_ratio)
            
        self.assertGreater(self.analyzer.confidence_score, 0.20)
        self.assertAlmostEqual(self.analyzer.bpm, 120.0, delta=5.0)
        self.assertGreater(self.analyzer._fly_count, 5)   # the flywheel's beats (the planned ones start at speaker time)

    def test_beat_tag_speaker_time_synchronization(self):
        self.analyzer._beats.enabled = False   # drives the flywheel's beat by hand: its speaker-time tag (BeatPlanner tags the same way)
        fps = 60.0
        dt = 1.0 / fps
        fps_ratio = 1.0

        # Frame 0: Distinctive Kick transient at lookahead ingestion
        self.listener.ingestion.multiband_fft_values.fill(0.0)
        self.listener.ingestion.multiband_fft_values[0:3] = [200.0, 150.0, 100.0]
        self.analyzer.detect_band_peaks(0.0, dt, fps_ratio)

        # Advance 299 frames of silence (total 300 frames = 5.0s lookahead delay)
        for frame in range(1, 300):
            self.listener.ingestion.multiband_fft_values.fill(0.0)
            self.analyzer.detect_band_peaks(frame * dt, dt, fps_ratio)

        # Frame 300: The Kick from Frame 0 reaches the speakers (T_speaker)
        # Simultaneously, inject a conflicting massive Hi-hat burst at microphone time (T_lookahead)
        self.listener.ingestion.multiband_fft_values.fill(0.0)
        self.listener.ingestion.multiband_fft_values[22:30] = 500.0

        # Force flywheel beat trigger at this frame
        self.analyzer.speaker_phase = 0.999
        self.analyzer.last_beat_time = -100.0
        self.analyzer.detect_band_peaks(300.0 * dt, dt, fps_ratio)

        self.assertTrue(self.analyzer.is_beat)
        # Unbuffered lookahead flux has massive hi-hat energy:
        self.assertGreater(float(np.sum(self.analyzer.band_flux[self.analyzer.hat_bands])), 1000.0)
        # But speaker beat_tag must evaluate to Bass/Kick at T_speaker:
        self.assertEqual(self.analyzer.current_beat_tag, "Bass/Kick")
        self.assertEqual(self.listener.beat_tag, "Bass/Kick")

    def test_band_flux_buffer_reset(self):
        self.analyzer.band_flux_buffer.fill(123.45)
        self.analyzer.band_flux_write_idx = 42
        self.analyzer.reset()
        self.assertEqual(self.analyzer.band_flux_write_idx, 0)
        self.assertTrue(np.all(self.analyzer.band_flux_buffer == 0.0))

    def test_beat_tag_speaker_time_snare_and_mid(self):
        self.analyzer._beats.enabled = False   # drives the flywheel's beat by hand: its speaker-time tag (BeatPlanner tags the same way)
        fps = 60.0
        dt = 1.0 / fps
        fps_ratio = 1.0

        # Mid-range instrument transient (e.g. synths/guitars in bands 8-12)
        self.analyzer.reset()
        self.listener.ingestion.multiband_fft_values.fill(0.0)
        self.listener.ingestion.multiband_fft_values[8:12] = 300.0
        self.analyzer.detect_band_peaks(0.0, dt, fps_ratio)

        for frame in range(1, 300):
            self.listener.ingestion.multiband_fft_values.fill(0.0)
            self.analyzer.detect_band_peaks(frame * dt, dt, fps_ratio)

        # Lookahead has kick, but speaker has mid
        self.listener.ingestion.multiband_fft_values.fill(0.0)
        self.listener.ingestion.multiband_fft_values[0:3] = 500.0

        self.analyzer.speaker_phase = 0.999
        self.analyzer.last_beat_time = -100.0
        self.analyzer.detect_band_peaks(300.0 * dt, dt, fps_ratio)

        self.assertTrue(self.analyzer.is_beat)
        self.assertEqual(self.analyzer.current_beat_tag, "Snare/Mid")
        self.assertEqual(self.listener.beat_tag, "Snare/Mid")

    def test_beat_tag_speaker_time_hihat_with_jitter(self):
        self.analyzer._beats.enabled = False   # drives the flywheel's beat by hand: its speaker-time tag (BeatPlanner tags the same way)
        fps = 60.0
        dt = 1.0 / fps
        fps_ratio = 1.0

        # Hi-hat transient with 1 frame jitter (frame 1 instead of frame 0)
        self.analyzer.reset()
        self.listener.ingestion.multiband_fft_values.fill(0.0)
        self.analyzer.detect_band_peaks(0.0, dt, fps_ratio)

        self.listener.ingestion.multiband_fft_values.fill(0.0)
        self.listener.ingestion.multiband_fft_values[22:30] = 500.0
        self.analyzer.detect_band_peaks(1.0 * dt, dt, fps_ratio)

        for frame in range(2, 300):
            self.listener.ingestion.multiband_fft_values.fill(0.0)
            self.analyzer.detect_band_peaks(frame * dt, dt, fps_ratio)

        # Lookahead has kick, but speaker has hi-hat with sub-frame timing offset
        self.listener.ingestion.multiband_fft_values.fill(0.0)
        self.listener.ingestion.multiband_fft_values[0:3] = 500.0

        self.analyzer.speaker_phase = 0.999
        self.analyzer.last_beat_time = -100.0
        self.analyzer.detect_band_peaks(300.0 * dt, dt, fps_ratio)

        self.assertTrue(self.analyzer.is_beat)
        self.assertEqual(self.analyzer.current_beat_tag, "Hi-hat/Cymbal")
        self.assertEqual(self.listener.beat_tag, "Hi-hat/Cymbal")

    def test_rhythm_salience_drum_groove_high(self):
        fps = 60.0
        dt = 1.0 / fps
        fps_ratio = 1.0
        self.analyzer.reset()

        # Feed 360 frames of a rhythmic drum groove (120 BPM = transient every 30 frames)
        for frame in range(360):
            current_time = frame * dt
            if frame % 30 == 0:
                self.listener.ingestion.multiband_fft_values.fill(0.0)
                self.listener.ingestion.multiband_fft_values[0:3] = [250.0, 180.0, 120.0]
                self.listener.ingestion.smoothed_total_power = 300.0
            else:
                self.listener.ingestion.multiband_fft_values.fill(0.0)
                self.listener.ingestion.multiband_fft_values[0:3] = [1.0, 0.5, 0.2]
                self.listener.ingestion.smoothed_total_power = 20.0

            self.analyzer.detect_band_peaks(current_time, dt, fps_ratio)

        self.assertGreater(self.analyzer.live_rhythm_salience, 0.60)
        self.assertGreater(self.analyzer.rhythm_salience, 0.60)

    def test_rhythm_salience_ambient_pad_low(self):
        fps = 60.0
        dt = 1.0 / fps
        fps_ratio = 1.0
        self.analyzer.reset()

        # Feed 300 frames of constant sustained ambient chords (zero onset flux after initial frame)
        self.listener.ingestion.multiband_fft_values.fill(0.0)
        self.listener.ingestion.multiband_fft_values[6:14] = 80.0
        self.listener.ingestion.smoothed_total_power = 200.0
        self.analyzer.detect_band_peaks(0.0, dt, fps_ratio)

        for frame in range(1, 300):
            current_time = frame * dt
            # Constant energy = dE = 0
            self.listener.ingestion.multiband_fft_values[6:14] = 80.0
            self.listener.ingestion.smoothed_total_power = 200.0
            self.analyzer.detect_band_peaks(current_time, dt, fps_ratio)

        self.assertLess(self.analyzer.live_rhythm_salience, 0.25)

    def test_rhythm_salience_silence_and_noise_low(self):
        fps = 60.0
        dt = 1.0 / fps
        fps_ratio = 1.0

        # Case A: Silence
        self.analyzer.reset()
        self.listener.ingestion.multiband_fft_values.fill(0.0)
        self.listener.ingestion.smoothed_total_power = 0.0
        for frame in range(180):
            self.analyzer.detect_band_peaks(frame * dt, dt, fps_ratio)
        self.assertLess(self.analyzer.live_rhythm_salience, 0.05)

        # Case B: Stationary unmetered noise
        self.analyzer.reset()
        rng = np.random.RandomState(42)
        initial_noise = rng.uniform(8.0, 10.0, size=32)
        self.analyzer.prev_fft_band_values[:] = initial_noise
        for frame in range(180):
            self.listener.ingestion.multiband_fft_values[:] = rng.uniform(8.0, 10.0, size=32)
            self.listener.ingestion.smoothed_total_power = 100.0
            self.analyzer.detect_band_peaks(frame * dt, dt, fps_ratio)
        self.assertLess(self.analyzer.live_rhythm_salience, 0.25)

    def test_rhythm_salience_lookahead_leads_speaker(self):
        fps = 60.0
        dt = 1.0 / fps
        self.listener.reset()
        self.listener.ingestion.useMicrophone = True

        import unittest.mock

        t_sim = [1000.0]
        def mock_time():
            t_sim[0] += dt
            return t_sim[0]

        with unittest.mock.patch('time.time', side_effect=mock_time):
            # Step 1: Ingest 60 frames (1.0 second) of a strong rhythmic drum groove
            for frame in range(60):
                if frame % 30 == 0:
                    self.listener.ingestion.multiband_fft_values.fill(0.0)
                    self.listener.ingestion.multiband_fft_values[0:3] = [300.0, 200.0, 150.0]
                    self.listener.ingestion.smoothed_total_power = 350.0
                else:
                    self.listener.ingestion.multiband_fft_values.fill(0.0)
                    self.listener.ingestion.smoothed_total_power = 10.0
                self.listener.update(fixed_dt=dt)

            # Lookahead salience snaps up fast (~50ms) to > 0.60
            self.assertGreater(self.listener.live_rhythm_salience, 0.60)
            # Delayed speaker salience is still 0.0 because 1.0s < 5.0s lookahead delay
            self.assertLess(self.listener.rhythm_salience, 0.25)

            # Step 2: Continue feeding groove past the 5.0s lookahead threshold (total 360 frames = 6.0s)
            for frame in range(60, 360):
                if frame % 30 == 0:
                    self.listener.ingestion.multiband_fft_values.fill(0.0)
                    self.listener.ingestion.multiband_fft_values[0:3] = [300.0, 200.0, 150.0]
                    self.listener.ingestion.smoothed_total_power = 350.0
                else:
                    self.listener.ingestion.multiband_fft_values.fill(0.0)
                    self.listener.ingestion.smoothed_total_power = 10.0
                self.listener.update(fixed_dt=dt)

            # Now the groove has arrived at the speaker playback time
            self.assertGreater(self.listener.rhythm_salience, 0.60)


if __name__ == '__main__':
    unittest.main()
