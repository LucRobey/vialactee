import math
import time
import numpy as np
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class AudioIngestion:
    def __init__(self, infos: Dict[str, Any]) -> None:
        self.useMicrophone          = infos.get("useMicrophone", True)
        self.dynamic_audio_latency = 0.069
        self.luminosite = max(0.0, min(1.0, float(infos.get("luminosity", 100)) / 100.0))
        self.sensi = max(0.0, float(infos.get("sensibility", 100)) / 100.0)
        self.nb_of_fft_band = int(infos.get("nb_of_fft_band", 16))
        self.nb_multiband = int(infos.get("nb_multiband", 32))

        self.build_asserved_fft_lists()
        self.build_asserved_total_power()

        # FFT Settings
        self.sample_rate = 44100
        self.buffer_size = 4096
        self.hanning_window = np.hanning(self.buffer_size)
        self.latest_audio: Optional[np.ndarray] = None      # the samples of this tick, taken by music/StyleSignal.py
        # Energy from 20 to 60 Hz of the latest window, 1.0 = full scale. The lowest Mel band is too wide to tell it.
        freqs = np.fft.rfftfreq(self.buffer_size, 1.0 / self.sample_rate)
        self._sub_lo, self._sub_hi = (int(i) for i in np.searchsorted(freqs, (20.0, 60.0)))
        self._sub_scale: float = 2.0 / (self.buffer_size * float(np.sum(self.hanning_window ** 2)))
        self.sub_mean_square: float = 0.0           # read by music/SubLevelSignal.py
        # Energy from 250 to 8000 Hz, in dB under full scale. None until a first sound is given.
        self._sound_lo, self._sound_hi = (int(i) for i in np.searchsorted(freqs, (250.0, 8000.0)))
        self.sound_db: Optional[float] = None       # read by music/SoundPresence.py
        # Power of each of the eleven frequencies from 54 to 162 Hz, same scale. Filled in place.
        self._bass_lo, self._bass_hi = 5, 16
        self.bass_powers: np.ndarray = np.zeros(self._bass_hi - self._bass_lo)      # read by music/BassLevelSignal.py
        
        fft_size = self.buffer_size // 2 + 1

        def build_mel_matrix(num_bands: int) -> np.ndarray:
            mat = np.zeros((num_bands, fft_size))
            def hz_to_mel(f): return 2595 * np.log10(1 + f / 700.0)
            def mel_to_hz(m): return 700 * (10**(m / 2595.0) - 1)
            lower_mel = hz_to_mel(20)
            upper_mel = hz_to_mel(20000)
            mel_points = np.linspace(lower_mel, upper_mel, num_bands + 2)
            hz_points = mel_to_hz(mel_points)
            bin_points = np.floor((self.buffer_size + 1) * hz_points / self.sample_rate).astype(int)
            for i in range(num_bands):
                start = min(bin_points[i], fft_size - 1)
                mid = min(bin_points[i + 1], fft_size - 1)
                end = min(bin_points[i + 2], fft_size - 1)
                if mid > start:
                    mat[i, start:mid] = np.linspace(0, 1, mid - start, endpoint=False)
                if end > mid:
                    mat[i, mid:end] = np.linspace(1, 0, end - mid, endpoint=False)
                band_sum = np.sum(mat[i, :])
                if band_sum > 0:
                    mat[i, :] /= band_sum
            return mat

        # 120 fine bands: quarter tones from 180 to 4070 Hz, then 12 wider ones up to 12 kHz. Filled in place.
        notes = self._build_note_matrix(freqs)
        used = np.flatnonzero(notes.any(axis=0))
        self._note_lo, self._note_hi = int(used[0]), int(used[-1]) + 1
        self._note_matrix: np.ndarray = np.ascontiguousarray(notes[:, self._note_lo:self._note_hi]) * (150.0 / (self.buffer_size / 1024.0))
        self.note_bands: np.ndarray = np.zeros(len(notes))                          # read by music/VocalPresentSignal.py

        # 80 bands, one per semitone from E1 (41 Hz) to B7. Filled in place.
        tones = self._build_semitone_matrix(freqs)
        used = np.flatnonzero(tones.any(axis=0))
        self._tone_lo, self._tone_hi = int(used[0]), int(used[-1]) + 1
        self._tone_matrix: np.ndarray = np.ascontiguousarray(tones[:, self._tone_lo:self._tone_hi]) * (150.0 / (self.buffer_size / 1024.0))
        self.semitone_bands: np.ndarray = np.zeros(len(tones))                      # read by music/ChordSignal.py

        # 16-band Mel filterbank (for visual modes and ring buffer)
        self.weight_matrix = build_mel_matrix(self.nb_of_fft_band)
        # 32-band high-resolution Mel filterbank (for MultiBandOnsetAudioAnalyzer)
        self.multiband_weight_matrix = build_mel_matrix(self.nb_multiband)

        self.chroma_matrix = np.zeros((self.nb_of_chroma, fft_size))
        bin_freqs = np.fft.rfftfreq(self.buffer_size, 1 / self.sample_rate)
        
        for k in range(fft_size):
            f = bin_freqs[k]
            if f > 30:
                pitch_midi = 69 + 12 * np.log2(f / 440.0)
                pitch_class = int(np.round(pitch_midi)) % 12
                self.chroma_matrix[pitch_class, k] = 1.0
                
        for i in range(self.nb_of_chroma):
            s = np.sum(self.chroma_matrix[i, :])
            if s > 0:
                self.chroma_matrix[i, :] /= s



    @staticmethod
    def _build_note_matrix(freqs: np.ndarray) -> np.ndarray:
        """One triangle of area 1 per fine band, each side at least one frequency of the spectrum wide."""
        step = freqs[1]
        rows = []
        for edges in (180.0 * 2.0 ** (np.arange(110) / 24.0), 4070.0 * (12000.0 / 4070.0) ** (np.arange(14) / 13.0)):
            for a, b, c in zip(edges, edges[1:], edges[2:]):
                a, c = min(a, b - step), max(c, b + step)
                row = np.maximum(0.0, np.minimum((freqs - a) / (b - a), (c - freqs) / (c - b)))
                rows.append(row / row.sum())
        return np.array(rows)

    @staticmethod
    def _build_semitone_matrix(freqs: np.ndarray) -> np.ndarray:
        """One triangle of area 1 per semitone (MIDI notes 28 to 107), each side at least one frequency of the spectrum wide."""
        step, rows = freqs[1], []
        edges = 440.0 * 2.0 ** ((np.arange(27, 109) - 69) / 12.0)
        for a, b, c in zip(edges, edges[1:], edges[2:]):
            a, c = min(a, b - step), max(c, b + step)
            row = np.maximum(0.0, np.minimum((freqs - a) / (b - a), (c - freqs) / (c - b)))
            rows.append(row / row.sum())
        return np.array(rows)

    def build_asserved_fft_lists(self) -> None:
        """Initialize the FFT band and chromagram analysis arrays."""
        self.nb_of_chroma = 12

        # FFT band arrays (nb_of_fft_band = 16 for visual modes, nb_multiband = 32 for rhythm analyzer)
        self.fft_band_values = np.zeros(self.nb_of_fft_band)
        self.multiband_fft_values = np.zeros(self.nb_multiband)
        self.smoothed_fft_band_values = np.zeros(self.nb_of_fft_band)
        self.band_means = np.zeros(self.nb_of_fft_band)
        self.band_mean_distances = np.zeros(self.nb_of_fft_band)
        self.asserved_fft_band = np.zeros(self.nb_of_fft_band)
        self.band_proportion = np.zeros(self.nb_of_fft_band)

        # Chromagram arrays (12 pitch classes)
        self.chroma_values = np.zeros(self.nb_of_chroma)
        self.smoothed_chroma_values = np.zeros(self.nb_of_chroma)
        
        
    def build_asserved_total_power(self) -> None:
        self.smoothed_total_power = 0
        self.asserved_total_power = 0
        self.total_power_gm = 100
        self.total_power_lm = 100

    def update_band_means_and_smoothed_values(self, fps_ratio: float) -> None:
        # ADSR Vectorization: Fast attack, slow release instead of static smooth_sensi
        attack = 0.2 ** fps_ratio
        release = 0.85 ** fps_ratio
        
        # Where NEW is greater than OLD, we use Attack. If OLD is greater, we use Release.
        # This makes lights snap hard to beats, but fade smoothly.
        smoothing = np.where(self.fft_band_values > self.smoothed_fft_band_values, attack, release)
        
        self.smoothed_fft_band_values = np.where(self.smoothed_fft_band_values < 1, 
                                                 self.fft_band_values, 
                                                 smoothing * self.smoothed_fft_band_values + (1 - smoothing) * self.fft_band_values)
        self.smoothed_fft_band_values = np.maximum(self.smoothed_fft_band_values, 0)
        
        # --- Chromagram Smoothing ---
        chroma_smoothing = np.where(self.chroma_values > self.smoothed_chroma_values, attack, release)
        self.smoothed_chroma_values = np.where(self.smoothed_chroma_values < 1,
                                                self.chroma_values,
                                                chroma_smoothing * self.smoothed_chroma_values + (1 - chroma_smoothing) * self.chroma_values)
        self.smoothed_chroma_values = np.maximum(self.smoothed_chroma_values, 0)
        
        retention_mean = 0.999 ** fps_ratio
        self.band_means = np.where(self.band_means < 1,
                                   self.smoothed_fft_band_values,
                                   retention_mean * self.band_means + (1 - retention_mean) * self.smoothed_fft_band_values)
        self.band_means = np.maximum(self.band_means, 0)
        
        distances_target = np.abs(self.smoothed_fft_band_values - self.band_means)
        self.band_mean_distances = np.where(self.band_mean_distances < 1,
                                            self.smoothed_fft_band_values / 2.0,
                                            retention_mean * self.band_mean_distances + (1 - retention_mean) * distances_target)
        
        total = np.sum(self.smoothed_fft_band_values)
        
        if total > 0:
            self.band_proportion = self.smoothed_fft_band_values / total
        else:
            self.band_proportion.fill(0.0)
                
                    
        
    def asserv_fft_bands_2(self, fps_ratio: float) -> None:
        min_bar = np.maximum(self.band_means - 2*self.band_mean_distances, 0)
        max_bar = self.band_means + 2*self.band_mean_distances
        
        diff = max_bar - min_bar
        # Avoid divide by zero safely
        safe_diff = np.where(diff == 0, 1.0, diff)
        
        self.asserved_fft_band = np.where(diff == 0, 
                                          0.5, 
                                          (self.smoothed_fft_band_values - min_bar) / safe_diff)
        
        self.asserved_fft_band = np.clip(self.asserved_fft_band, 0.0, 1.0)

    def apply_fake_fft(self, fps_ratio: float) -> None:
        self.fft_band_values += np.random.randint(-10, 11, size=self.nb_of_fft_band)
        self.fft_band_values = np.where(self.fft_band_values <= 0, 20, self.fft_band_values)
        self.multiband_fft_values += np.random.randint(-10, 11, size=self.nb_multiband)
        self.multiband_fft_values = np.where(self.multiband_fft_values <= 0, 20, self.multiband_fft_values)
        
    def process_raw_audio(self, audio_data: np.ndarray) -> None:
        self.latest_audio = audio_data
        windowed_data = audio_data * self.hanning_window
        fft_result = np.abs(np.fft.rfft(windowed_data))
        scale = 150.0 / (self.buffer_size / 1024.0)
        
        # 16-band Mel projection for chandelier lighting modes
        mel_bands = np.dot(self.weight_matrix, fft_result) * scale
        self.fft_band_values[:] = mel_bands.astype(int)

        # 32-band high-resolution Mel projection for MultiBandOnsetAudioAnalyzer
        multiband_mel = np.dot(self.multiband_weight_matrix, fft_result) * scale
        self.multiband_fft_values[:] = multiband_mel

        chroma_bands = np.dot(self.chroma_matrix, fft_result) * scale
        self.chroma_values[:] = chroma_bands

        sub = fft_result[self._sub_lo:self._sub_hi]
        self.sub_mean_square = float(sub.dot(sub)) * self._sub_scale
        heard = fft_result[self._sound_lo:self._sound_hi]
        self.sound_db = 10.0 * math.log10(float(heard.dot(heard)) * self._sub_scale + 1e-12)
        np.square(fft_result[self._bass_lo:self._bass_hi], out=self.bass_powers)
        self.bass_powers *= self._sub_scale
        np.dot(self._note_matrix, fft_result[self._note_lo:self._note_hi], out=self.note_bands)
        np.dot(self._tone_matrix, fft_result[self._tone_lo:self._tone_hi], out=self.semitone_bands)



    def asserv_total_power(self, fps_ratio: float) -> None:
        instantPower = np.sum(self.fft_band_values)

        retention_power = 0.5 ** fps_ratio
        self.smoothed_total_power = retention_power * self.smoothed_total_power + (1 - retention_power) * instantPower

        if (self.smoothed_total_power > self.total_power_lm):
            self.total_power_lm = self.smoothed_total_power
        else:
            self.total_power_lm *= (0.9998 ** fps_ratio)  

        if (self.smoothed_total_power > self.total_power_gm):
            self.total_power_gm = 1.01 * self.smoothed_total_power
        else:
            safe_gm = max(self.total_power_gm, 1e-9)
            self.total_power_gm *= 1 + (0.005 * fps_ratio) * ( (self.total_power_lm/safe_gm) - 0.9)

        safe_gm = max(self.total_power_gm, 1e-9)
        self.asserved_total_power += min(1.0, 0.4 * fps_ratio) * ( self.smoothed_total_power/safe_gm - self.asserved_total_power)
