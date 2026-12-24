"""The fake Art-Net controller (tools/fake_controller) judges messages rightly.

Messages are built by hand from the Art-Net 4 specification. The same checks
over the real network are in tools/fake_controller/practice.py.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

FOLDER = str(Path(__file__).resolve().parents[1] / "tools" / "fake_controller")
sys.path.insert(0, FOLDER)
try:
    import artnet_rules as rules
    from controller import Controller
    from flash_counter import FlashCounter
finally:
    sys.path.remove(FOLDER)

SENDER = "10.0.0.5"
SYNC = b"Art-Net\x00\x00\x52\x00\x0e\x00\x00"
POLL = b"Art-Net\x00\x00\x20\x00\x0e\x00\x00"


def dmx(universe=1, sequence=1, values=bytes(510), length=None):
    length = len(values) if length is None else length
    return (b"Art-Net\x00\x00\x50\x00\x0e" + bytes([sequence, 0])
            + universe.to_bytes(2, "little") + length.to_bytes(2, "big") + values)


class Bench:
    def __init__(self, universes=(1, 2), **settings):
        self.controller = Controller(universes, reply_delay=lambda: 0.5, **settings)

    def send(self, message, at, ip=SENDER, port=6454, broadcast=False):
        return self.controller.receive(message, ip, port, at, broadcast)

    def remarks(self, at):
        return " | ".join(n["text"] for n in self.controller.state(at)["remark_list"])

    def refusals(self, at):
        return " | ".join(n["text"] for n in self.controller.state(at)["refusals"])

    def lamps(self, universe=1):
        return self.controller._universes[universe].shown


@pytest.fixture
def bench():
    return Bench()


def test_reads_every_field_of_a_correct_message():
    message = rules.read_message(dmx(0x1234, 77, b"\x01\x02\x03\x04"))
    assert (message.universe, message.sequence, message.values, message.remarks) == (
        0x1234, 77, b"\x01\x02\x03\x04", [])


@pytest.mark.parametrize("message, reason", [
    (b"Art-Nut" + dmx()[7:], "Does not start"),
    (dmx()[:8] + b"\x50\x00" + dmx()[10:], "wrong order"),
    (dmx()[:8] + b"\x34\x12" + dmx()[10:], "Unknown"),
    (dmx()[:11] + b"\x0d" + dmx()[12:], "Protocol"),
    (dmx(length=0xFE01), "Length has"),
    (dmx(values=bytes(512), length=2), "Length has"),
    (dmx(values=bytes(509)), "odd"),
    (dmx(values=bytes(514)), "between 2 and 512"),
    (dmx(values=b""), "between 2 and 512"),
    (dmx(values=bytes(100), length=512), "fewer values"),
    (dmx()[:17], "header"),
    (dmx()[:9], "cut short"),
    (dmx(universe=0x8001), "15 bits"),
    (SYNC[:13], "cut short"),
    (POLL[:12], "cut short"),
])
def test_refuses_wrong_messages(message, reason):
    with pytest.raises(rules.Refused, match=reason):
        rules.read_message(message)


def test_a_refused_message_leaves_the_lamps_alone(bench):
    bench.send(dmx(values=b"\x10" * 510), 0)
    assert bench.send(dmx(sequence=2, values=b"\xff" * 510), 0.02, broadcast=True) == "refused"
    assert bench.lamps() == b"\x10" * 510


def test_sequence_runs_from_255_to_1_and_late_messages_are_refused(bench):
    assert bench.send(dmx(sequence=254), 0) == "accepted"
    assert bench.send(dmx(sequence=255), 0.02) == "accepted"
    assert bench.send(dmx(sequence=1), 0.04) == "accepted"
    assert bench.send(dmx(sequence=1), 0.05) == "refused"
    assert bench.send(dmx(sequence=254), 0.06) == "refused"
    assert bench.remarks(0.06) == ""
    assert bench.send(dmx(sequence=4), 0.08) == "accepted"
    assert bench.controller.state(0.08)["lost"] == 2


def test_a_restarted_sender_may_begin_at_any_sequence(bench):
    bench.send(dmx(sequence=9), 0)
    assert bench.send(dmx(sequence=1), 2) == "accepted"


def test_refuses_unknown_universe_and_second_sender(bench):
    assert bench.send(dmx(universe=9), 0) == "refused"
    bench.send(dmx(), 0)
    assert bench.send(dmx(sequence=2), 1, ip="10.0.0.6") == "refused"
    assert "second sender" in bench.refusals(1)
    assert bench.send(dmx(sequence=2), 10.5, ip="10.0.0.6") == "accepted"


def test_artsync_shows_the_universes_together(bench):
    bench.send(dmx(1, 1, b"\x01" * 6), 0)
    assert bench.lamps(1) == b"\x01" * 6        # no ArtSync yet: shown at once
    bench.send(dmx(2, 1, b"\x01" * 6), 0)
    bench.send(SYNC, 0)
    bench.send(dmx(1, 2, b"\x02" * 6), 0.02)
    bench.send(dmx(2, 2, b"\x02" * 6), 0.02)
    assert bench.lamps(1) == bench.lamps(2) == b"\x01" * 6
    bench.send(SYNC, 0.02)
    assert bench.lamps(1) == bench.lamps(2) == b"\x02" * 6
    assert bench.controller.state(0.02)["torn"] == 0


def test_artsync_before_a_full_picture_is_noticed(bench):
    bench.send(dmx(1), 0)
    bench.send(SYNC, 0)
    assert bench.controller.state(0)["torn"] == 1
    assert "missing universe 2" in bench.remarks(0)


def test_artsync_must_come_from_the_picture_sender(bench):
    bench.send(dmx(1), 0)
    assert bench.send(SYNC, 0, ip="10.0.0.6") == "refused"


def test_without_artsync_for_4_seconds_pictures_show_at_once_again(bench):
    bench.send(dmx(1), 0)
    bench.send(SYNC, 0)
    bench.send(dmx(1, 2, b"\x07" * 510), 0.5)
    bench.controller.tick(3.9)
    assert bench.lamps() == bytes(510)
    bench.controller.tick(4.0)
    assert bench.lamps() == b"\x07" * 510
    assert "ArtSync stopped" in bench.remarks(4.0)


def test_silence_is_noticed_and_the_last_picture_held(bench):
    bench.send(dmx(values=b"\x09" * 510), 0)
    bench.send(dmx(sequence=2, values=b"\x09" * 510), 1.0)
    assert bench.remarks(1.0) == ""
    bench.controller.tick(2.2)
    assert "Universe 1 was silent" in bench.remarks(2.2)
    state = bench.controller.state(9)
    assert state["universes"][0]["longest_silence"] == 8
    assert bench.lamps() == b"\x09" * 510


def test_remarks_on_port_rate_and_missing_sequence():
    bench = Bench([1], max_rate=44)
    for i in range(60):
        bench.send(dmx(sequence=i + 1), i / 60)
    bench.send(dmx(sequence=0), 1.0, port=50000)
    for words in ("More than 44", "No sequence number", "port 50000"):
        assert words in bench.remarks(1.0)


def test_answers_artpoll_with_all_its_universes():
    bench = Bench([1, 2, 3, 4, 5, 0x123], ip="10.0.0.9")
    bench.send(POLL, 0, broadcast=True)
    assert bench.controller.due_replies(0.4) == []
    replies = bench.controller.due_replies(0.5)
    announced = []
    for index, (reply, ip) in enumerate(replies, start=1):
        assert ip == SENDER
        assert len(reply) == 239
        assert reply[:16] == b"Art-Net\x00\x00\x21" + bytes([10, 0, 0, 9]) + b"\x36\x19"
        assert reply[211] == index
        for port in range(reply[173]):
            assert reply[174 + port] == 0x80
            announced.append(reply[18] << 8 | reply[19] << 4 | reply[190 + port])
    assert announced == [1, 2, 3, 4, 5, 0x123]


def test_targeted_artpoll_is_answered_only_for_our_universes(bench):
    def targeted(low, high):
        return (POLL[:12] + b"\x20\x00" + high.to_bytes(2, "big")
                + low.to_bytes(2, "big"))
    bench.send(targeted(50, 60), 0)
    assert bench.controller.due_replies(1) == []
    bench.send(targeted(2, 60), 1)
    assert len(bench.controller.due_replies(2)) == 1


def count_flashes(light, seconds=4, lamps=4):
    """Most flashes seen in one second, for light(t, lamp) giving R, G, B."""
    counter = FlashCounter(lamps, 3)
    most = np.zeros(lamps, dtype=int)
    for frame in range(seconds * 40):
        now = frame / 40
        counter.show([c for lamp in range(lamps) for c in light(now, lamp)], now)
        most = np.maximum(most, counter.per_lamp(now))
    return most.tolist()


@pytest.mark.parametrize("per_second", [1, 2, 3, 4, 5, 10])
def test_counts_known_flashes(per_second):
    assert count_flashes(
        lambda t, _: [255 * (t * per_second % 1 < 0.5)] * 3) == [per_second] * 4


def test_counts_smooth_flashes_and_each_colour():
    wave = lambda t, _: [127 + 127 * np.sin(2 * np.pi * 5 * t)] * 3
    assert count_flashes(wave) == [5] * 4
    blue = lambda t, _: [0, 0, 255 * (t * 5 % 1 < 0.5)]
    assert count_flashes(blue) == [5] * 4
    red_blue = lambda t, _: [255, 0, 0] if t * 5 % 1 < 0.5 else [0, 0, 255]
    assert count_flashes(red_blue) == [5] * 4


def test_small_or_bright_changes_are_not_flashes():
    assert count_flashes(lambda t, _: [100 + 20 * (t * 5 % 1 < 0.5)] * 3) == [0] * 4
    assert count_flashes(lambda t, _: [205 + 50 * (t * 5 % 1 < 0.5)] * 3) == [0] * 4
    assert count_flashes(lambda t, _: [min(255, 60 * t)] * 3) == [0] * 4


def test_flashes_count_when_a_quarter_of_the_lamps_flash():
    def most(flashing_lamps):
        bench = Bench([1])
        for frame in range(80):
            lit = bytes([255 * (frame // 4 % 2)] * 3 * flashing_lamps)
            bench.send(dmx(1, frame + 1, lit.ljust(300, b"\0")), frame / 40)
        return bench.controller.state(2)

    assert most(24)["most_flashes"] == 0
    assert most(24)["most_busiest_lamp"] == 5
    assert most(25)["most_flashes"] == 5
