"""Five transitions that wait for something in the music. Lab prototypes: see stage.py.

Each show alternates between two pictures, so that the passage from one to the other can be seen.
None of the signals of listener.signals read here is rated by the owner yet.
"""
from __future__ import annotations

import math

import numpy as np

from modes.Band_vu_mode import Band_vu_mode
from modes.Beat_blast_kick_mode import Beat_blast_kick_mode
from modes.Chromatic_chaser_mode import Chromatic_chaser_mode
from modes.Middle_bar_mode import Middle_bar_mode
from research.choreography.candidates.Chord_shapes_mode import Chord_shapes_mode
from research.choreography.candidates.Layer_cake_mode import Layer_cake_mode
from research.choreography.candidates.Rally_mode import Rally_mode
from research.choreography.candidates.Singers_lantern_mode import Singers_lantern_mode
from research.choreography.candidates.The_band_mode import The_band_mode
from research.choreography.candidates.The_bounce_mode import The_bounce_mode
from research.choreography.kit import VOICE, WHITE, Hold, clamp, follow
from research.choreography.shows.stage import Layer, Show

WALK = ("v1", "h10", "h11", "h00", "v2", "h20", "v3", "h31", "h32", "h30", "v4")     # a walk around the room


def mix(old: np.ndarray, new: np.ndarray, share: np.ndarray) -> np.ndarray:
    """`new` where `share` (one value per LED) is 1, `old` where it is 0."""
    return old + (new - old) * share[:, None]


class The_floor_comes_back(Show):
    """The kick leaves: the old picture drains up out of the pillars over 6 s, until only the canopy plays.
    The kick returns: the new picture fills the pillars from the floor in 0.3 s, then the rest of the room.
    After a riser the landing is the big one: the whole room at once. Reads breakdown, kick, riser."""

    DRAIN_S, FILL_S = 6.0, 0.3

    def setup(self) -> None:
        stage = self.stage
        self.pictures = [Layer(stage, Band_vu_mode), Layer(stage, Beat_blast_kick_mode)]
        self.away = Hold(0.0, 0.0)
        self.gone = 0.0                         # seconds since the kick left
        self.landed = 10.0
        self.waiting = False
        self.big = False
        self.since_riser = 99.0
        self.blank = np.zeros((stage.total, 3))

    def draw(self) -> np.ndarray:
        stage, dt = self.stage, self.stage.dt
        old, new = self.pictures[0].draw(), self.pictures[1].draw()
        self.since_riser = 0.0 if stage.s("riser", False) else self.since_riser + dt
        away = bool(stage.s("breakdown", False))
        if away and not self.waiting and self.landed > 3.0:
            self.waiting, self.gone = True, 0.0
            self.note("the kick leaves: the picture starts to drain")
        self.landed += dt
        if self.waiting:
            self.gone += dt
            if not away:
                self.waiting = False
                if self.gone > 4.0:             # long enough to be a real return: the new picture lands
                    self.pictures.reverse()
                    old, new = new, old
                    self.landed, self.big = 0.0, self.since_riser < 5.0
                    self.note("the kick is back: the new picture lands" + (" on the whole room (after a riser)" if self.big else ""))
        if self.waiting:
            line = 1.12 * clamp(self.gone / self.DRAIN_S)
            keep = np.clip((stage.alt - line) / 0.1 + 1.0, 0.0, 1.0)
            keep = np.maximum(keep, stage.canopy)
            keep = np.where(stage.bridges > 0, clamp(1.0 - self.gone / self.DRAIN_S), keep)
            return old * keep[:, None]
        if self.landed < 3.0:
            line = -0.1 + 1.3 * clamp(self.landed / self.FILL_S)
            share = np.clip((line - stage.alt) / 0.1, 0.0, 1.0)
            rest = 1.0 if self.big else clamp((self.landed - 0.3) / 1.2)
            share = np.where(stage.pillars > 0, share, np.minimum(share, rest) if self.big else rest)
            pillars_before = np.where(stage.pillars > 0, 0.0, 1.0)      # they were empty: nothing of the old picture there
            out = mix(self.pictures[1].frame * pillars_before[:, None], self.pictures[0].frame, share)
            crest = np.exp(-((stage.alt - line) / 0.06) ** 2) * stage.pillars * (0.9 if self.landed < 0.45 else 0.0)
            return out + crest[:, None] * WHITE
        return old


class The_voice_walks_in(Show):
    """Two seconds before the singer comes in, one inner pillar takes the new picture; the room follows once the
    voice is there. When the voice leaves, that pillar keeps the singer's picture for two more bars.
    Reads vocal_present and vocal_level, five seconds ahead: it cannot work with a live microphone."""

    needs_ahead = True

    EARLY_S, QUIET_S = 2.0, 8.0

    def setup(self) -> None:
        self.band = Layer(self.stage, The_bounce_mode)
        self.song = Layer(self.stage, Singers_lantern_mode)
        self.door = self.stage.mask("v2")
        self.far = np.abs(self.stage.x - 292.0 / 431.0) + 0.3 * np.abs(self.stage.alt - 0.4)
        self.far = self.far / self.far.max()
        self.voice = Hold(0.25, 3.0)
        self.quiet = 99.0
        self.open = 0.0                         # the pillar
        self.room = 0.0                         # the rest
        self.after = 0.0
        self.called = False
        self.breath = 0.0

    def entrance_in(self) -> float:
        """Seconds before the next real entrance of the voice, or a large number. Weak ones are refused."""
        sung = [bool(m.vocal_present) for m in self.stage.ahead]
        for i, on in enumerate(sung):
            if on:
                rest = sung[i:]
                return i * self.stage.dt if len(rest) < 30 or sum(rest) > 0.4 * len(rest) else 99.0
        return 99.0

    def draw(self) -> np.ndarray:
        stage, dt = self.stage, self.stage.dt
        band, song = self.band.draw(), self.song.draw()
        singing = self.voice(bool(stage.s("vocal_present", False)), dt)
        self.quiet = 0.0 if stage.s("vocal_present", False) else self.quiet + dt
        if not singing and not self.called and self.quiet > self.QUIET_S and self.entrance_in() <= self.EARLY_S:
            self.called = True
            self.note("the pillar changes: the voice comes in 2 s")
        if singing:
            if self.room == 0.0:
                self.note("the voice is there: the room follows")
            self.called = False
            self.after = 2.0 * 4.0 * 60.0 / max(60.0, float(stage.s("bpm", 120.0)))
        else:
            self.after = max(0.0, self.after - dt)
        self.open = clamp(self.open + (dt / 0.5 if singing or self.called or self.after > 0.0 else -dt / 1.0))
        self.room = clamp(self.room + (dt / 1.2 if singing else -dt / 1.5))
        share = np.clip((1.25 * self.room - self.far) / 0.25, 0.0, 1.0)
        share = np.maximum(share, self.door * self.open)
        self.breath = clamp(self.breath + dt / 2.0) if self.called else follow(self.breath, 0.0, 0.3, 0.3, dt)
        if self.breath > 0.01:                          # the pillar breathes in: a warm light opens before the voice
            door = stage.seg["v2"]
            away = np.abs(2.0 * stage.along[door] - 1.0)
            glow = np.exp(-(away / (0.06 + 0.4 * self.breath)) ** 2) * (0.35 + 0.65 * self.breath)
            song[door] = np.maximum(song[door] * (1.0 - min(1.0, 4.0 * self.breath)), glow[:, None] * VOICE)
        return mix(band, song, share)


class The_last_lamp(Show):
    """The song dies: the light retreats strip by strip with the sound, down to one warm lamp. In the silence a slow
    dim glow breathes around that lamp. The next song opens from it. Reads breakdown and loudness."""

    def setup(self) -> None:
        self.old = Layer(self.stage, The_band_mode)
        self.new = Layer(self.stage, Chord_shapes_mode)
        self.order = {name: i for i, name in enumerate(("v1", "h30", "h10", "v4", "h32", "h00", "h31", "h11", "v3", "h20", "v2"))}
        lamp = self.stage.seg["v2"].start + 60
        xy = np.stack([self.stage.x * 1.75, self.stage.alt], axis=1)
        self.away_from_lamp = np.sqrt(((xy - xy[lamp]) ** 2).sum(axis=1))
        self.lamp = np.exp(-(self.away_from_lamp / 0.012) ** 2)
        self.gain = np.ones(11)
        self.high = 0.5                         # how loud the song was
        self.dying = False
        self.quiet = 0.0
        self.sound = 0.0
        self.bloom = 9.0                        # radius of the new song's picture
        self.calm = 0.0
        self.current = self.old

    def draw(self) -> np.ndarray:
        stage, dt = self.stage, self.stage.dt
        old, new = self.old.draw(), self.new.draw()
        loud = stage.level("loudness")
        silent = loud < 0.12
        self.quiet = self.quiet + dt if silent else 0.0
        self.sound = 0.0 if silent else self.sound + dt
        if not self.dying:
            self.high = follow(self.high, loud, 0.5, 12.0, dt)
            if stage.s("breakdown", False) and loud < 0.72 * self.high or self.quiet > 0.3:
                self.dying = True
                self.note("the song is dying: the strips go out one by one")
        elif self.sound > 0.4 and (self.calm > 0.02 or loud > 0.85 * self.high):
            self.dying = False
            if self.calm > 0.02:
                self.current = self.new if self.current is self.old else self.old
                self.bloom, self.high = 0.0, loud
                self.note("the next song opens from the lamp")
        left = clamp(loud / max(0.2, 0.75 * self.high)) if self.dying else 1.0
        if self.dying and self.calm > 0.02:
            left = 0.0                              # only the lamp, until the next song opens
        for name, i in self.order.items():
            on = 1.0 if left * 11.0 > 10.0 - i + 0.5 else 0.0
            g = self.gain[i] = follow(self.gain[i], on, 0.4, 0.35, dt)
            stage_slice = stage.seg[name]
            self.current.frame[stage_slice] *= g
        out = self.current.frame.copy()
        self.bloom = min(9.0, self.bloom + dt * 0.9)
        if self.bloom < 3.0:
            out *= np.clip((self.bloom - self.away_from_lamp) / 0.15, 0.0, 1.0)[:, None]
        self.calm = clamp(self.calm + (dt / 3.0 if self.quiet > 0.8 else -dt / 1.5))
        breath = 0.5 - 0.5 * math.cos(2.0 * math.pi * self.quiet / 6.0)
        halo = np.exp(-(self.away_from_lamp / (0.05 + 0.5 * self.calm * breath)) ** 2) * 0.16 * self.calm
        lit = clamp(1.4 - 2.0 * left) if self.dying else clamp(1.0 - self.bloom)
        return out + (0.95 * lit * self.lamp + halo)[:, None] * VOICE


class One_strip_per_bar(Show):
    """On the first beat of each bar one strip passes to the new picture, in a walk around the room: eleven bars
    later everything has changed. Waits while the kick is away. Reads beat, bar_position, kick_present."""

    def setup(self) -> None:
        self.pictures = [Layer(self.stage, Layer_cake_mode), Layer(self.stage, Rally_mode)]
        self.share = np.zeros(self.stage.total)
        self.goal = np.zeros(11)
        self.step = 0
        self.turn = 1.0

    def draw(self) -> np.ndarray:
        stage = self.stage
        first, second = self.pictures[0].draw(), self.pictures[1].draw()
        if stage.s("beat", False) and stage.s("bar_position", 1) == 1 and stage.s("kick_present", True):
            self.goal[self.step] = self.turn
            self.note(f"strip {WALK[self.step]} changes")
            self.step += 1
            if self.step == 11:
                self.step, self.turn = 0, 1.0 - self.turn
        for i, name in enumerate(WALK):
            part = self.share[stage.seg[name]]
            part += np.clip(self.goal[i] - part, -stage.dt / 0.4, stage.dt / 0.4)
        return mix(first, second, self.share)


class Change_one_thing(Show):
    """A picture has a place, a colour and a movement. Every four bars one of the three changes and the two others
    carry on; all three change together only when the kick returns after a break. Reads beat, breakdown."""

    PLACES = (("v1", "v2", "v3", "v4"), ("h00", "h20", "h30", "v2", "v3"), ("h10", "h11", "h31", "h32", "v1", "v4"))
    COLOURS = ((np.array([0.0, 230.0, 255.0]), np.array([90.0, 0.0, 255.0])),
               (np.array([255.0, 120.0, 0.0]), np.array([255.0, 0.0, 60.0])),
               (np.array([60.0, 255.0, 60.0]), np.array([0.0, 120.0, 200.0])))
    NAMES = ("the place", "the colour", "the movement")

    def setup(self) -> None:
        self.moves = [Layer(self.stage, Middle_bar_mode), Layer(self.stage, Rally_mode), Layer(self.stage, Chromatic_chaser_mode)]
        self.masks = [self.stage.mask(*p) for p in self.PLACES]
        self.now = [0, 0, 0]
        self.weight = [np.array([1.0, 0.0, 0.0]) for _ in range(3)]
        self.beats = 0
        self.next = 1
        self.gone = 0.0

    def draw(self) -> np.ndarray:
        stage, dt = self.stage, self.stage.dt
        self.beats += int(bool(stage.s("beat", False)))
        away = bool(stage.s("breakdown", False))
        if not away and self.gone > 5.0:
            self.now = [(n + 1) % 3 for n in self.now]
            self.beats = 0
            self.note("the kick is back: everything changes")
        elif self.beats >= 16 and not away:
            self.beats = 0
            self.now[self.next] = (self.now[self.next] + 1) % 3
            self.note(self.NAMES[self.next] + " changes")
            self.next = (self.next + 1) % 3
        self.gone = self.gone + dt if away else 0.0
        for w, n in zip(self.weight, self.now):
            goal = np.zeros(3)
            goal[n] = 1.0
            w += np.clip(goal - w, -dt / 0.5, dt / 0.5)
        shape = sum(w * layer.draw().max(axis=1) for w, layer in zip(self.weight[2], self.moves)) / 255.0
        place = sum(w * m for w, m in zip(self.weight[0], self.masks))
        near = sum(w * c[0] for w, c in zip(self.weight[1], self.COLOURS))
        far = sum(w * c[1] for w, c in zip(self.weight[1], self.COLOURS))
        ink = near + (far - near) * np.abs(2.0 * self.stage.along - 1.0)[:, None]
        return (shape * place)[:, None] * ink
