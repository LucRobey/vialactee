"""`one_strip_per_bar`: one strip passes to the new look on the first beat of each bar (transitions/walk.py)."""
import random

from transitions.api import InstallationSnapshot, MusicSnapshot, OrderAck, SegmentDescriptor, create_transition_service
from transitions.walk import ORDER

MODES = ("Rainbow", "Power Bar", "Hyper Strobe", "Metronome", "Rally")
DT = 1 / 30


def room(blocked=()):
    service = create_transition_service({"auto_transition_time": 1000.0})
    service.set_installation(InstallationSnapshot(segments=tuple(
        SegmentDescriptor(name=f"Segment {i}", id=i, orientation="vertical" if i[0] == "v" else "horizontal",
                          available_modes=MODES, active_mode="Nothing", is_blocked=i in blocked) for i in ORDER)))
    return service


def play(service, seconds, start=0.0, bars=True, beats=True, **more):
    """120 beats a minute. Returns [(time, strip), ...] of the orders."""
    out, n = [], round(seconds / DT)
    for k in range(n):
        f = k + round(start / DT)
        beat = beats and f % 15 == 0
        music = MusicSnapshot(is_beat=beat, beat_phase=(f % 15) / 15 if beats else 0.5, beat_trust=0.9 if beats else 0.0,
                              bar_position=(f // 15) % 4 + 1 if bars else 0, **more)
        orders = service.update(DT, music)
        if orders:
            out += [(f * DT, o.segment.split()[-1]) for o in orders.orders]
            assert all(o.technique == "one_strip_per_bar" for o in orders.orders)
            service.acknowledge(OrderAck(accepted=tuple(o.segment for o in orders.orders)))
    return out


def test_one_strip_changes_on_each_first_beat_in_a_walk_around_the_room():
    service = room()
    service.request_next("one_strip_per_bar")
    steps = play(service, 30.0)
    assert [s for _, s in steps] == list(ORDER)
    assert all(abs(t % 2.0) < 1e-6 for t, _ in steps)
    assert all(abs(b - a - 2.0) < 1e-6 for (a, _), (b, _) in zip(steps, steps[1:]))
    assert not service.get_status().is_pending


def test_it_waits_for_the_kick_but_not_for_ever():
    service = room()
    service.request_next("one_strip_per_bar")
    first = play(service, 3.0)
    assert len(first) == 2 or len(first) == 1
    assert play(service, 8.0, start=3.0, is_kick_away=True) == []
    assert len(play(service, 8.0, start=11.0, is_kick_away=True)) == 1


def test_without_a_bar_it_counts_four_beats_and_without_a_beat_it_goes_on():
    service = room()
    service.request_next("one_strip_per_bar")
    steps = play(service, 12.0, bars=False)
    assert len(steps) >= 5 and all(abs(b - a - 2.0) < 1e-6 for (a, _), (b, _) in zip(steps, steps[1:]))
    assert 3 <= len(play(service, 12.0, start=12.0, bars=False, beats=False)) <= 4


def test_a_blocked_strip_stays_out():
    service = room(blocked=("v2",))
    service.request_next("one_strip_per_bar")
    assert [s for _, s in play(service, 30.0)] == [s for s in ORDER if s != "v2"]


def test_hold_stops_the_walk():
    service = room()
    service.request_next("one_strip_per_bar")
    assert play(service, 5.0)
    service.set_locked(True)
    assert play(service, 10.0, start=5.0) == []
    assert not service.get_status().is_pending


def test_a_new_part_does_not_stop_the_walk_and_a_drop_does():
    service = room()
    service.request_next("one_strip_per_bar")
    play(service, 5.0)
    assert service._manager.walk.active
    service._director.cooldown_remaining = 0.0
    service.update(DT, MusicSnapshot(is_verse_chorus_change=True))
    assert service._manager.walk.active
    service.request_drop()
    assert service.update(DT, MusicSnapshot()).orders[0].technique == "explosion"
    assert not service._manager.walk.active


def test_the_timer_picks_it_now_and_then_on_a_groove_only():
    def walks(**music):
        random.seed(1)
        n = 0
        for _ in range(60):
            service = room()
            service.set_auto_interval(0.05)
            for _ in range(4):
                service.update(DT, MusicSnapshot(beat_trust=0.9, beat_phase=0.0, **music))
            n += service._manager.walk.active
        return n
    assert 3 <= walks(is_rhythmic=True, bar_position=2) <= 25
    assert walks(is_rhythmic=False, bar_position=2) == 0
    assert walks(is_rhythmic=True, bar_position=0) == 0


def test_the_timer_does_not_cut_a_walk_short():
    service = room()
    service.request_next("one_strip_per_bar")
    service.set_auto_interval(3.0)
    assert [s for _, s in play(service, 22.1)] == list(ORDER)
