"""The "who is playing" family of the choreography lab: the kit, its modes, the transitions and the show ideas."""
import importlib
from types import SimpleNamespace

import numpy as np
import pytest

from music.api import MusicSignals
from research.choreography import kit
from research.choreography.profile import flashes_per_second, light
from research.choreography.shows import ideas, transitions
from research.choreography.shows.film import find
from research.choreography.shows.programme import PROGRAMME
from research.choreography.shows.stage import SR, Stage, perform

FPS = 60
CODES = [i.code for i in PROGRAMME]
MODES = [c for c in CODES if c.endswith("_mode")]
# not held to 3 flashes on this made-up drumming: copies of modes that also read the raw spectrum
KIT_MODES = [c for c in MODES if issubclass(getattr(importlib.import_module(f"research.choreography.candidates.{c}"), c), kit.KitMode)]


def listener():
    context = SimpleNamespace(is_silent=False, is_real_beat=False, is_drop_impact=False, energy=0.5, tension=0.2, beat_trust=0.8, salience=0.8,
                              vertical_center=0.5, scene="GROOVE", drop_progress=0.0, is_syncopated=False, is_buildup=False)
    return SimpleNamespace(signals=MusicSignals(), context=context, dt=1 / FPS, fps_ratio=1.0, beat_phase=0.0, beat_count=0, is_beat=False,
                           beat_trust=0.8, beat_confidence=0.8, beat_tag="Bass/Kick", bpm=120.0, nb_of_fft_band=16, asserved_total_power=0.5, rhythm_salience=0.8,
                           asserved_fft_band=np.full(16, 0.5), band_flux=np.zeros(16), fft_band_values=np.full(16, 0.5), smoothed_fft_band_values=np.full(16, 0.5),
                           band_proportion=np.full(16, 1 / 16), band_means=np.full(16, 0.5), chroma_values=np.zeros(12), smoothed_chroma_values=np.zeros(12))


def play(code, frames, change=None):
    ears = listener()
    stage = Stage(ears)
    show = find(code)(stage)
    out = []
    for k in range(frames):
        ears.beat_phase = (k % 30) / 30.0
        ears.is_beat = k % 30 == 0
        ears.beat_count = k // 30
        ears.context.is_real_beat = ears.is_beat
        ears.asserved_fft_band[:] = 0.5 + 0.4 * np.sin(0.1 * k + np.arange(16))
        ears.band_flux[:] = 60.0 if ears.is_beat else 0.0
        stage.t = k / FPS
        if change is not None:
            change(k, ears, stage)
        out.append(np.clip(show.draw(), 0, 255).astype(np.uint8))
    return np.stack(out), show


@pytest.mark.parametrize("code", CODES)
def test_draws_when_every_signal_is_empty(code):
    frames, _ = play(code, 300)
    assert frames.shape[1:] == (1304, 3)
    assert frames.max() > 40, "with an empty record it must still show something"


@pytest.mark.parametrize("code", KIT_MODES)
def test_a_wild_drummer_never_makes_more_than_three_flashes(code):
    def wild(k, ears, stage):
        s = ears.signals
        s.kick, s.snare = float(k % 9 == 0), float(k % 14 == 5)
        s.drums_level = 1.0 if k % 9 < 3 else 0.1
        s.bass_level, s.other_level, s.vocal_level = 0.6, 0.5, 0.7
        s.vocal_present = s.drums_present = s.other_present = s.kick_present = True
        s.breakdown, s.loudness, s.brightness, s.chord = False, 0.8, 0.5, ("C", "G", "A:min", "F")[k // 40 % 4]
        s.beat, s.bar_position = k % 30 == 0, 1 + k // 30 % 4
    frames, _ = play(code, 420, wild)
    lit = light(frames[60:])
    height = Stage(listener()).alt
    for zone in (height >= 0, height < 1 / 3, (height >= 1 / 3) & (height <= 2 / 3), height > 2 / 3):
        assert flashes_per_second(lit[:, zone].mean(axis=1), FPS) <= 3.0


def test_the_promise_waits_for_the_kick():
    def score(k, ears, stage):
        s = ears.signals
        s.breakdown, s.kick = 120 <= k < 600, float(not 120 <= k < 600 and k % 30 == 0)
        s.loudness = 0.7
    frames, show = play("The_promise", 640, score)
    middle = show.inward < 0.03
    assert [t for t, text in show.log if "meet" in text] == [10.0]
    assert frames[400:600][:, middle].max() < 40 and frames[606][middle].max() > 150, "only the kick closes the thread"


def test_the_live_room_never_knows_what_comes_next():
    """Two songs that are the same for 4 s: the room shows the same thing for 4 s."""
    rng = np.random.default_rng(1)
    one = (0.2 * rng.standard_normal(6 * SR)).astype(np.float32)
    one[:: SR // 2] = 1.0
    two = one.copy()
    two[4 * SR :] = 0.0
    shows = {code: (find(code), [(0.0, 5.0)]) for code in ("The_band_mode", "The_promise", "Home_and_away")}
    a, b = perform(one, shows), perform(two, shows)
    for code in shows:
        np.testing.assert_array_equal(a[code]["frames"][: 4 * FPS], b[code]["frames"][: 4 * FPS])
    assert any((a[code]["frames"][4 * FPS :] != b[code]["frames"][4 * FPS :]).any() for code in shows)


def live_ears(**slots):
    analyzer = SimpleNamespace(lookahead_seconds=0.0, hardware_latency=5 / 60)
    return SimpleNamespace(analyzer=analyzer, dynamic_audio_latency=0.0625, signals=SimpleNamespace(**slots))


def test_the_live_snare_is_guessed_where_it_will_fall():
    snare, lit = kit.SnareAhead(live_ears()), []
    late = round((5 / 60 + 0.0625 + 5 / 60) * FPS)                   # the analyzer says it this much after its light was due
    for k in range(900):
        played = k < 600 and (k - late) % 60 == 30                   # beats 2 and 4 at 120 beats a minute, until 10 s
        if snare(0.8 if played else 0.0, k % 30 == 0, 120.0, 1 / FPS) > 0.0:
            lit.append(k)
    assert lit and all(min(k % 60, 60 - k % 60) in range(28, 33) for k in lit)
    assert min(lit) < 330 and max(lit) < 760, "found within two bars, and silent soon after the drummer stops"


def test_the_live_floor_hears_the_kick_leave_and_return():
    ears = live_ears(band_sub=0.0, drums_level=0.8, breakdown=False)
    floor, moves = kit.Floor(ears), []
    for k in range(1500):
        kicks = not 600 <= k < 1200 and k % 30 < 8
        ears.signals.band_sub = 0.9 if kicks or k in range(660, 668) else 0.1        # one lone deep hit at 11 s
        before = floor.away
        floor(1 / FPS)
        if floor.away != before:
            moves.append((round(k / FPS, 1), floor.away))
    assert [away for _, away in moves] == [True, False]
    assert 10.0 < moves[0][0] < 13.0 and moves[1][0] == 20.0


def test_the_voice_opens_one_pillar_then_the_room():
    def score(k, ears, stage):
        s = ears.signals
        s.vocal_present, s.vocal_level = k >= 400, 0.8 if k >= 400 else 0.0
        s.beat, s.bar_position, s.bpm = k % 30 == 0, 1 + k // 30 % 4, 120.0
    _, show = play("The_voice_walks_in", 640, score)
    times = [t for t, _ in show.log]
    assert len(times) == 2 and times[0] < 7.0 and times[1] == 8.0


def test_the_memory_recognises_a_passage_and_not_a_new_one():
    rng = np.random.default_rng(3)
    memory = ideas.Memory()
    verse, bridge = [(["C", "F", "G", "D"][rng.integers(4)], rng.random(8)) for _ in range(32)], [(["A", "E", "B", "C#"][rng.integers(4)], rng.random(8)) for _ in range(48)]
    t = 0.0
    answers = []
    for name, levels in verse + bridge + verse:
        values = {**dict(zip(ideas.LEVELS, levels)), "chord": name, "beat": True}
        stage = SimpleNamespace(t=t, s=lambda key, default=None, v=values: v.get(key, default))
        memory.listen(stage)
        answers.append(memory.recall())
        t += 0.5
    assert answers[-1] == 31, "the end of the second verse is the end of the first"
    assert all(a is None for a in answers[60:80])


def test_the_floor_comes_back_empties_the_pillars_and_lands_on_the_kick():
    def score(k, ears, stage):
        s = ears.signals
        s.breakdown = 120 <= k < 600
        s.kick, s.kick_present, s.loudness = float(not s.breakdown and k % 30 == 0), not s.breakdown, 0.7
        s.band_bass = s.band_mid = s.band_high = 0.7
    frames, show = play("The_floor_comes_back", 640, score)
    pillars = Stage(listener()).pillars > 0
    assert frames[590][pillars].max() == 0 and frames[590][~pillars].max() > 40
    assert frames[630][pillars].max() > 40
    assert [t for t, _ in show.log] == [2.0, 10.0]


def test_chord_names():
    assert kit.chord_parts("G#:min") == (8, True) and kit.chord_parts("C") == (0, False)
    assert kit.chord_parts("N") is None and kit.chord_parts(None) is None


def test_a_hold_needs_time_both_ways():
    hold = kit.Hold(0.2, 0.5)
    assert [hold(True, 0.1) for _ in range(3)] == [False, True, True]
    assert [hold(False, 0.1) for _ in range(6)] == [True, True, True, True, False, False]


def test_every_walk_covers_the_eleven_strips():
    assert sorted(transitions.WALK) == sorted(Stage(listener()).seg)
