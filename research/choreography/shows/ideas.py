"""Eight ideas for the show as a whole. Lab prototypes: see stage.py.

None of the signals of listener.signals read here is rated by the owner yet.
"""
from __future__ import annotations

import math
from typing import List, Optional

import numpy as np

from modes.Avalanche_bands_mode import Avalanche_bands_mode
from modes.Beat_blast_kick_mode import Beat_blast_kick_mode
from modes.Middle_bar_mode import Middle_bar_mode
from modes.Rainbow_mode import Rainbow_mode
from modes.Ripple_kick_mode import Ripple_kick_mode
from research.choreography.candidates.Groove_loop_mode import Groove_loop_mode
from research.choreography.candidates.Layer_cake_mode import Layer_cake_mode
from research.choreography.candidates.Rally_mode import Rally_mode
from research.choreography.candidates.Slingshot_mode import Slingshot_mode
from research.choreography.kit import VOICE, WHITE, AutoRange, Floor, Hold, Ration, chord_parts, clamp, follow, hue_colour
from research.choreography.shows.stage import Layer, Show
from research.choreography.shows.transitions import WALK

LEVELS = ("loudness", "drums_level", "bass_level", "other_level", "vocal_level", "band_sub", "band_high", "brightness")


class Memory:
    """Remembers the song beat by beat and answers: when did we hear this passage before?"""

    SPAN, APART_S, SURE = 16, 30.0, 0.72

    def __init__(self) -> None:
        self.when: List[float] = []
        self.chords: List[int] = []
        self.levels: List[np.ndarray] = []
        self._sum = np.zeros(len(LEVELS))
        self._n = 0

    def listen(self, stage) -> bool:
        """Call once per frame. True when a beat has been added."""
        self._sum += [float(stage.s(name, 0.0)) for name in LEVELS]
        self._n += 1
        if not stage.s("beat", False):
            return False
        parts = chord_parts(stage.s("chord", "N"))
        self.when.append(stage.t)
        self.chords.append(-1 if parts is None else parts[0] + 12 * parts[1])
        self.levels.append(self._sum / self._n)
        self._sum, self._n = np.zeros(len(LEVELS)), 0
        return True

    def recall(self) -> Optional[int]:
        """The beat, at least 30 s ago, where the last 16 beats were heard before; None when there is none."""
        n = len(self.when)
        if n < 2 * self.SPAN:
            return None
        chords, levels = np.array(self.chords), np.array(self.levels)
        now_c, now_l = chords[-self.SPAN :], levels[-self.SPAN :]
        now_l = now_l - now_l.mean(axis=0)
        best, score = None, self.SURE
        for end in range(self.SPAN, n + 1):
            if self.when[-1] - self.when[end - 1] < self.APART_S:
                break
            then_c = chords[end - self.SPAN : end]
            then_l = levels[end - self.SPAN : end]
            same = float(((then_c == now_c) & (now_c >= 0)).mean())
            level_gap = float(np.abs(then_l.mean(axis=0) - levels[-self.SPAN :].mean(axis=0)).mean())
            then_l = then_l - then_l.mean(axis=0)
            shape = float((then_l * now_l).sum() / (math.sqrt(float((then_l**2).sum() * (now_l**2).sum())) + 1e-6))
            total = 0.5 * same + 0.5 * max(0.0, shape) - 0.5 * level_gap
            if total > score:
                best, score = end - 1, total
        return best


class Same_chorus_same_picture(Show):
    """Remembers which picture was on at each moment of the song. When a change is due it asks: have I heard this
    before? If so the picture of that moment comes back, with one strip more each time. It never causes a change.
    Reads chord, beat and eight levels."""

    MODES = (Rally_mode, Layer_cake_mode, Middle_bar_mode, Slingshot_mode, Rainbow_mode, Groove_loop_mode)
    STRIPS = (("v1", "v2", "v3", "v4"), ("h00", "v2", "v3", "h20"), ("h10", "h11", "h31", "h32", "h00"), ("v1", "v4", "h20", "h11", "h32"))
    EVERY = 16                                          # a change is due every 16 beats

    def setup(self) -> None:
        self.layers = [Layer(self.stage, m) for m in self.MODES]
        self.memory = Memory()
        self.played: List[tuple] = []                   # for each beat: (picture, how many times it has come back)
        self.picture, self.back = 0, 0                  # which picture, and how many extra strips
        self.made = 1
        self.share = {name: 0.0 for name in self.stage.seg}
        self.weight = np.zeros(len(self.MODES))

    def strips(self) -> List[str]:
        own = list(self.STRIPS[(self.picture * 3 + self.picture // 6) % 4])
        return own + [name for name in WALK if name not in own][: 2 * self.back]

    def draw(self) -> np.ndarray:
        stage, dt = self.stage, self.stage.dt
        if self.memory.listen(stage):
            if len(self.memory.when) % self.EVERY == 0:
                found = self.memory.recall()
                if found is not None:
                    picture, back = self.played[found]
                    seen = max(b for p, b in self.played if p == picture)
                    self.back = min(3, seen + 1) if picture != self.picture else self.back
                    self.picture = picture
                    then = self.memory.when[found]
                    self.note(f"recognised {int(then // 60)}:{int(then % 60):02d}, picture {picture + 1} comes back")
                else:
                    self.picture, self.back = self.made, 0
                    self.made += 1
                    self.note(f"new passage, picture {self.picture + 1}")
            self.played.append((self.picture, self.back))
        lit = self.strips()
        for name in self.share:
            self.share[name] = clamp(self.share[name] + (dt if name in lit else -dt) / 0.5)
        goal = np.zeros(len(self.MODES))
        goal[self.picture % len(self.MODES)] = 1.0
        self.weight += np.clip(goal - self.weight, -dt / 0.5, dt / 0.5)
        out = np.sum([w * layer.draw() for w, layer in zip(self.weight, self.layers)], axis=0)
        # each picture has its own pair of colours, so that a picture can be recognised
        turn = (self.picture * 0.37) % 1.0
        self.ink = getattr(self, "ink", hue_colour(turn))
        self.ink = self.ink + (hue_colour(turn) - self.ink) * (1.0 - math.exp(-dt / 0.2))
        out = out.max(axis=1)[:, None] / 255.0 * (0.75 * self.ink + 0.25 * out)
        for name, g in self.share.items():
            out[stage.seg[name]] *= g
        return out


class The_promise(Show):
    """A sign used for nothing else. The kick has left: a thin warm thread starts from both ends of the canopy and grows
    toward the middle. The longer the wait, the closer the two halves, but they never touch by themselves: only the
    kick makes them meet. Nobody knows when, the installation neither. Reads band_sub, drums_level, breakdown, loudness."""

    HALF_WAY_S = 5.0

    def setup(self) -> None:
        self.base = Layer(self.stage, Beat_blast_kick_mode)
        self.floor = Floor(self.stage.listener)
        lamps = np.flatnonzero(self.stage.canopy)          # counted lamp by lamp: the canopy has gaps
        self.inward = np.ones(self.stage.total)            # 1 at both ends of the canopy, 0 at its middle lamp
        self.inward[lamps[np.argsort(self.stage.x[lamps])]] = np.abs(np.linspace(-1.0, 1.0, len(lamps)))
        self.reach = 0.0                                   # how far the thread has come, 1 = the two halves touch
        self.shown = 0.0
        self.burst = 9.0
        self.loud = 0.5

    def draw(self) -> np.ndarray:
        stage, dt = self.stage, self.stage.dt
        out = self.base.draw().copy()
        was, gone = self.shown, self.floor.gone
        away = self.floor(dt)
        self.burst += dt
        self.loud = follow(self.loud, stage.level("loudness"), 0.2, 0.6, dt)
        if away:
            if was == 0.0:
                self.note("the kick has left: the thread starts")
                self.reach = 0.0
            self.shown = clamp(self.shown + dt / 0.8)
            waited = max(0.0, self.floor.gone - 1.6)
            self.reach = follow(self.reach, 0.92 * waited / (waited + self.HALF_WAY_S), 0.3, 0.3, dt)
        elif self.floor.landed and gone > 3.0:
            self.burst, self.shown = 0.0, 0.0
            self.note(f"the kick is back after {gone:.0f} s: the two halves meet")
        else:
            self.shown = clamp(self.shown - dt / 0.5)
        dark = max(self.shown, clamp(1.0 - self.burst / 0.8))
        out *= (1.0 - 0.9 * stage.canopy * dark)[:, None]
        if self.shown > 0.0:
            nervous = 0.012 * self.reach * self.loud * math.sin(31.0 * stage.t)     # it trembles more and more
            edge = 1.0 - self.reach + nervous
            thread = np.where(self.inward > edge, 0.25 + 0.3 * self.reach, 0.0) + (0.7 + 0.5 * self.reach) * np.exp(-((self.inward - edge) / 0.02) ** 2)
            out += (self.shown * thread * stage.canopy)[:, None] * VOICE
        elif self.burst < 1.5:
            closed = clamp(self.burst / 0.08)                                       # the gap closes at once, then it glows
            light = np.where(self.inward > (1.0 - self.reach) * (1.0 - closed), 1.0, 0.0) * math.exp(-self.burst / 0.4)
            out += (light * stage.canopy)[:, None] * VOICE
        return out


class Wash:
    """A plain moving light over the whole room, for ideas that are about colour."""

    def __init__(self, stage) -> None:
        self.stage, self.phase, self.loud, self.punch = stage, 0.0, 0.5, 0.0
        self.kick = Ration()

    def shape(self, speed: float = 1.0) -> np.ndarray:
        stage, dt = self.stage, self.stage.dt
        self.phase += dt * 0.35 * speed
        self.loud = follow(self.loud, stage.level("loudness"), 0.4, 0.8, dt)
        self.kick.tick(dt)
        self.punch *= math.exp(-dt / 0.18)
        if stage.s("kick", 0.0) and self.kick.take():
            self.punch = 1.0
        wave = 0.5 + 0.5 * np.sin(2.0 * math.pi * (1.5 * stage.alt + 1.2 * stage.x - self.phase))
        low = np.clip(1.0 - stage.alt / 0.35, 0.0, 1.0)
        return (0.12 + 0.55 * wave**2) * (0.4 + 0.6 * self.loud) + 0.5 * self.punch * low


class Family:
    """The family of chords the song lives in: the seven notes that fit what has been heard, updated all along."""

    MAJOR = (0, 2, 4, 5, 7, 9, 11)

    def __init__(self) -> None:
        self.time = np.zeros(24)
        self.home = -1
        self.fits = np.zeros((12, 24), dtype=bool)
        for key in range(12):
            notes = {(key + s) % 12 for s in self.MAJOR}
            for c in range(24):
                root, third = c % 12, 3 if c >= 12 else 4
                self.fits[key, c] = {root, (root + third) % 12, (root + 7) % 12} <= notes

    def listen(self, chord, dt: float) -> Optional[int]:
        parts = chord_parts(chord)
        if parts is None:
            return None
        c = parts[0] + 12 * parts[1]
        self.time[c] += dt
        if self.time.sum() > 15.0:
            score = self.fits @ self.time
            if self.home < 0 or score.max() > 1.05 * score[self.home]:
                self.home = int(score.argmax())
        return c

    def outside(self, c: Optional[int]) -> bool:
        return self.home >= 0 and c is not None and not self.fits[self.home, c]


class Home_and_away(Show):
    """The song lives in a family of chords. Inside the family the colours stay at home; a chord from outside lets one
    foreign colour in at the far ends of the strips, for as long as it lasts. Reads chord."""

    SURE_S = 0.4                                        # live: a stranger must last this long to be believed

    uses_ahead = True                                   # with a look-ahead: the next second is known already

    def setup(self) -> None:
        self.wash, self.family = Wash(self.stage), Family()
        self.away = 0.0
        self.out_for = 0.0
        self.ends = np.clip((np.abs(2.0 * self.stage.along - 1.0) - 0.35) / 0.3, 0.0, 1.0)
        self.was = False

    def draw(self) -> np.ndarray:
        stage, dt = self.stage, self.stage.dt
        outside = self.family.outside(self.family.listen(stage.s("chord", "N"), dt))
        # ignore a stranger that does not last
        soon = [self.family.outside(None if (p := chord_parts(m.chord)) is None else p[0] + 12 * p[1]) for m in list(stage.ahead)[: int(1.0 / dt)]]
        self.out_for = self.out_for + dt if outside else 0.0
        believed = outside and (self.was or (sum(soon) > 0.7 * len(soon) if soon else self.out_for > self.SURE_S))
        if believed and not self.was:
            self.note(f"away: the chord {stage.s('chord', 'N')} is not of the family")
        elif self.was and not believed:
            self.note("home again")
        self.was = believed
        self.away = follow(self.away, 1.0 if believed else 0.0, 0.25, 0.5, dt)
        ink = np.array([0.0, 90.0, 255.0]) + (np.array([0.0, 225.0, 220.0]) - np.array([0.0, 90.0, 255.0])) * stage.alt[:, None]
        foreign = (self.ends * self.away)[:, None]
        shape = self.wash.shape()[:, None]
        return shape * ink * (1.0 - foreign) + foreign * (0.45 + 0.55 * shape) * np.array([255.0, 60.0, 0.0])


class The_held_chord(Show):
    """While one chord lasts, colours and movement slowly come to rest; only the drums still show. When it changes at
    last, everything breathes out in one slow wave. Reads chord."""

    def setup(self) -> None:
        self.wash = Wash(self.stage)
        self.chord: Optional[tuple] = None
        self.pending: Optional[tuple] = None
        self.pending_for = 0.0
        self.held = 0.0
        self.wave = 9.0
        self.size = 0.0
        self.hue = 0.55
        self.ink = hue_colour(self.hue)

    def draw(self) -> np.ndarray:
        stage, dt = self.stage, self.stage.dt
        parts = chord_parts(stage.s("chord", "N"))
        self.held += dt
        self.wave += dt
        if parts is not None and parts != self.chord:
            self.pending_for = self.pending_for + dt if parts == self.pending else 0.0
            self.pending = parts
            if self.pending_for > 0.25:
                if self.held > 8.0:
                    self.wave, self.size = 0.0, clamp(self.held / 12.0)
                    self.note(f"the chord moves after {self.held:.0f} s: the wave leaves")
                self.chord, self.held = parts, 0.0
                self.hue = parts[0] / 12.0
        else:
            self.pending_for = 0.0
        rest = clamp((self.held - 3.0) / 9.0)           # 0 moving, 1 asleep
        self.ink = self.ink + (hue_colour(self.hue) - self.ink) * (1.0 - math.exp(-dt / 0.6))
        spread = 0.18 * (1.0 - rest)
        side = np.sin(2.0 * math.pi * (stage.x + 0.1 * stage.t))[:, None]
        other = hue_colour(self.hue + spread)
        shape = self.wash.shape(1.0 - 0.97 * rest) * (1.0 - 0.55 * rest)
        out = shape[:, None] * (self.ink + (other - self.ink) * (0.5 + 0.5 * side))
        if self.wave < 4.0:
            front = self.wave * 0.45 - 0.1
            distance = np.hypot(1.5 * (stage.x - 0.68), stage.alt - 0.1)
            crest = np.exp(-((distance - 1.4 * front) / 0.16) ** 2) * self.size * clamp((4.0 - self.wave) / 1.5)
            out += crest[:, None] * (0.6 * self.ink + 0.4 * WHITE)
        return out


class Earned_light(Show):
    """The full room is a reward. Two pillars at first, four with the kick, the bridges with the voice or after a
    while, everything for 15 s on the first real return of the kick, and four fifths afterwards. Opens by itself
    after two minutes. Reads kick_present, vocal_present, band_sub, drums_level, breakdown."""

    def setup(self) -> None:
        stage = self.stage
        self.base = Layer(stage, Avalanche_bands_mode)
        self.groups = [stage.mask("v2", "v3"), stage.mask("v1", "v4"), stage.bridges, stage.canopy]
        self.open = np.array([1.0, 0.0, 0.0, 0.0])
        self.kick = Hold(2.0, 9e9)
        self.voice = Hold(1.0, 9e9)
        self.floor = Floor(stage.listener)
        self.party: Optional[float] = None

    def draw(self) -> np.ndarray:
        stage, dt = self.stage, self.stage.dt
        picture = self.base.draw()
        kick, voice = self.kick.state, self.voice.state
        if self.kick(bool(stage.s("kick_present", False)), dt) and not kick:
            self.note("the kick is there: four pillars")
        if (self.voice(bool(stage.s("vocal_present", False)), dt) and not voice):
            self.note("the voice is there: the bridges open")
        gone = self.floor.gone
        self.floor(dt)
        if self.party is None and stage.t > 45.0 and (self.floor.landed and gone > 6.0 or stage.t > 120.0):
            self.party = stage.t
            self.note("the full room, for the first time")
        party = self.party is not None
        goal = np.array([1.0, float(self.kick.state or party), float(self.voice.state or party), float(party)])
        self.open += np.clip(goal - self.open, -dt, dt / (0.25 if party else 1.0))
        since = 0.0 if self.party is None else stage.t - self.party
        gain = 0.65 if not party else 1.0 if since < 15.0 else max(0.8, 1.0 - 0.1 * (since - 15.0))
        mask = sum(o * g for o, g in zip(self.open, self.groups))
        return picture * (gain * mask)[:, None]


class Everyone_has_a_seat(Show):
    """Each musician keeps one place for the whole song, whatever the mode: the voice on an inner pillar, guitars and
    keyboards on the other, the bass on the low bridges, the drums outside. The owner of a place sets its light.
    The mode changes every 8 bars, so that one can see the places stay. Reads the four levels and beat."""

    SEATS = {"vocal_level": ("v2", "h20"), "other_level": ("v3", "h32", "h11"), "bass_level": ("h10", "h31"), "drums_level": ("v1", "v4", "h00", "h30")}
    SPEED = {"vocal_level": (0.05, 0.35), "other_level": (0.3, 0.6), "bass_level": (0.1, 0.4), "drums_level": (0.03, 0.3)}

    def setup(self) -> None:
        stage = self.stage
        self.layers = [Layer(stage, m) for m in (Rainbow_mode, Middle_bar_mode, Ripple_kick_mode)]
        self.masks = {k: stage.mask(*v) for k, v in self.SEATS.items()}
        self.value = {k: 0.0 for k in self.SEATS}
        self.range = {k: AutoRange() for k in self.SEATS}
        self.weight = np.array([1.0, 0.0, 0.0])
        self.now, self.beats = 0, 0
        self.jump = Ration()

    def draw(self) -> np.ndarray:
        stage, dt = self.stage, self.stage.dt
        self.beats += int(bool(stage.s("beat", False)))
        if self.beats >= 32:
            self.beats, self.now = 0, (self.now + 1) % 3
            self.note("another mode, the same places")
        goal = np.zeros(3)
        goal[self.now] = 1.0
        self.weight += np.clip(goal - self.weight, -dt / 0.8, dt / 0.8)
        picture = sum(w * layer.draw() for w, layer in zip(self.weight, self.layers))
        gain = np.zeros(stage.total)
        self.jump.tick(dt)
        for name, mask in self.masks.items():
            raw = stage.level(name)
            level = clamp((raw - 0.3) / 0.55) if name == "vocal_level" else self.range[name](raw, dt)
            if name == "drums_level" and level > self.value[name] + 0.15 and self.jump.since > 0.06 and not self.jump.take():
                level = self.value[name]
            self.value[name] = follow(self.value[name], level, *self.SPEED[name], dt)
            floor = 0.35 if name == "drums_level" else 0.04     # the modes pulse on the drums already
            gain += mask * (floor + (1.0 - floor) * self.value[name] ** 1.3)
        return picture * gain[:, None]


class The_diary(Show):
    """Each song leaves three lamps on the canopy: the colour of its family of chords, how bright its sound was, how
    deep its bass was. Between two songs the canopy shows the evening so far. Reads chord, brightness, band_sub, loudness."""

    def setup(self) -> None:
        self.base = Layer(self.stage, Layer_cake_mode, ("v1", "v2", "v3", "v4", "h10", "h11", "h31", "h32"))
        self.canopy = np.flatnonzero(self.stage.canopy)
        self.canopy = self.canopy[np.argsort(self.stage.x[self.canopy])]
        self.marks: List[np.ndarray] = []
        self.quiet = 0.0
        self.show = 0.0
        self.fresh = 9.0
        self.begin()

    def begin(self) -> None:
        self.family = Family()
        self.bright = self.deep = self.n = 0.0
        self.kept = False

    def draw(self) -> np.ndarray:
        stage, dt = self.stage, self.stage.dt
        out = self.base.draw().copy()
        silent = stage.level("loudness") < 0.12
        self.quiet = self.quiet + dt if silent else 0.0
        self.fresh += dt
        if not silent:
            if self.kept:
                self.begin()
            self.family.listen(stage.s("chord", "N"), dt)
            self.bright += stage.level("brightness")
            self.deep += stage.level("band_sub")
            self.n += 1.0
        elif self.quiet > 0.8 and not self.kept and self.n * dt > 8.0:
            self.kept, self.fresh = True, 0.0
            score = self.family.fits @ self.family.time
            colour = hue_colour(int(score.argmax()) / 12.0)
            self.marks.append((colour + (WHITE - colour) * 0.35 * self.bright / self.n) * (0.45 + 0.55 * self.deep / self.n))
            self.note(f"song {len(self.marks)} leaves its mark")
        self.show = clamp(self.show + (dt / 0.8 if self.quiet > 0.8 else -dt / 1.5))
        if self.show > 0.0:
            width, gap = 9, 5                           # wider than three lamps, so that it can be seen on a screen
            for i, mark in enumerate(self.marks[-24:]):
                spot = self.canopy[4 + i * (width + gap) : 4 + i * (width + gap) + width]
                new = i == len(self.marks[-24:]) - 1
                glow = clamp(self.fresh / 1.2) * (1.0 + 0.5 * math.exp(-self.fresh)) if new else 1.0
                out[spot] += self.show * glow * mark
        return out


class The_round(Show):
    """The pillars sing in canon: the first plays live, each of the others repeats it one beat later. In a break the
    delays shrink to nothing and the four are together again when the kick returns. Reads beat, bpm, band_sub, drums_level, breakdown."""

    ORDER = ("v1", "v2", "v3", "v4")

    def setup(self) -> None:
        self.voice = Layer(self.stage, Slingshot_mode, ("v1",))
        self.size = self.stage.seg["v1"].stop - self.stage.seg["v1"].start
        self.past = np.zeros((600, self.size, 3))
        self.k = 0
        self.apart = 1.0
        self.period = 0.5
        self.out = np.zeros((self.stage.total, 3))
        self.was_away = False
        self.floor = Floor(self.stage.listener)
        self.tints = [np.array(c) for c in ((0.15, 1.0, 1.0), (0.5, 0.45, 1.0), (1.0, 0.3, 0.9), (1.0, 0.55, 0.15))]

    def draw(self) -> np.ndarray:
        stage, dt = self.stage, self.stage.dt
        self.past[self.k % 600] = self.voice.draw()[stage.seg["v1"]]
        self.period = follow(self.period, 60.0 / max(50.0, float(stage.s("bpm", 120.0))), 0.5, 0.5, dt)
        away = self.floor(dt)
        if away != self.was_away:
            self.note("the kick leaves: the pillars come together" if away else "together on the kick, then the canon starts again")
            self.was_away = away
        self.apart = clamp(self.apart + (-dt / 3.0 if away else dt / 6.0))
        for i, name in enumerate(self.ORDER):
            back = min(self.k, 599, int(round(i * self.period * self.apart / dt)))
            light = self.past[(self.k - back) % 600].max(axis=1)[:, None]
            self.out[stage.seg[name]] = light * self.tints[i] * (1.0 if i == 0 else 0.9)
        self.k += 1
        return self.out
