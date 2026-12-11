"""
research/choreography/candidates/Christmas_street_mode.py - PROTOTYPE, step 1 of Christmas Street.
Lead: transient
Secondary: beat

One idea: the inner pillars are candy canes whose red and white stripes jump up on every heard kick, and the
top bars are a fairy-light garland whose odd and even bulbs swap on every beat.

The outer pillars (trees) and the rungs (bells) come in step 2 and stay black here.

The canes. With P the period in LEDs, LED i counted from the floor, and s the climb:
    white where ((i - s) mod P) < P/2, red elsewhere
A kick adds P/2 to s, reached in about 0.1 s, so red and white swap places while climbing. The white also
jumps from WHITE_REST to full and falls back, which is the punch. The climb alone keeps the light constant.

White: global mode Law 4 keeps white for one-frame flashes. The owner allowed steady white stripes for this mode
(2026-12-11). docs/contracts/global_mode_contract.md gets that exception if the mode is promoted.

Flash safety: the white jumps at most every WHITE_GAP_S (0.44 s, as in Ripple_kick_mode; 0.34 s gave 3.5 flashes in
one second on made-up fast hits, the limit is 3). A kick that comes sooner, from PUNCH_GAP_S (0.34 s), still climbs.

Signals read from listener.signals, through utils/heard.py, each with a fallback for when the slot is empty:
None of these signals is rated by the owner yet (docs/contracts/music_analyzer_contract.md, section 6.1, rule 6).

    kick                    fallback: note attacks (a jump of the summed band_flux)
    kick_present, no_beat   fallback: none needed. While the kick is away, note attacks move the canes instead,
                            with a softer punch; while there is no beat, the garland swaps on a slow timer

A lab candidate: it is not registered and never runs on the installation. No array is created in run().
"""
import math
from typing import Any, Dict, List

import numpy as np

from modes.Ensemble_mode_base import Ensemble_mode_base
from utils.cast import CAST_TOPOLOGY, CastClock, Fixture
from utils.heard import KICK_DECAY_S, PUNCH_GAP_S, Heard

CANES: str = "canes"
GARLAND: str = "garland"
_GROUP_PART: Dict[str, str] = {"core_pillar": CANES, "wing": GARLAND, "crown": GARLAND}

STRIPE_LEDS: int = 24            # P: one red and one white stripe (about 7 pairs on a pillar)
CLIMB_RATE_HZ: float = 25.0      # 92% of the climb is done in 0.1 s
WHITE_REST: float = 0.35         # white stripes between two kicks (drive value; looks about 66% bright)
WHITE_GAP_S: float = 0.44        # between two jumps of the white (flash safety)
SOFT_PUNCH: float = 0.5          # punch of a note attack, against 1.0 for the strongest kick

ATTACK_SHARE: float = 0.45       # a note attack: the flux reaches this share of its recent peak
ATTACK_FLOOR: float = 1.0        # flux under this is noise
ATTACK_PEAK_DECAY_HZ: float = 0.15

BULB_PITCH: int = 8              # LEDs from one bulb to the next
BULB_LEDS: int = 5               # lit LEDs in a bulb, the rest of the pitch is black wire
SWAP_RATE_HZ: float = 30.0       # bulbs swap in about 0.1 s
NO_BEAT_PACE: float = 0.6        # slow timer, as in modes/Cast_mode_base.py

RED = (255.0, 0.0, 0.0)
BULBS = ((255.0, 0.0, 0.0), (255.0, 170.0, 0.0), (0.0, 255.0, 30.0), (0.0, 90.0, 255.0))


class Christmas_street_mode(Ensemble_mode_base):
    """
    Christmas Street, step 1: candy canes and a garland.
    Lead: transient (kick)
    Secondary: beat
    Part canes:   inner pillars; red and white stripes climb half a period on each kick (transient)
    Part garland: top bars; odd and even bulbs swap on each beat (beat)
    """

    LEAD: str = "transient"
    SECONDARY: tuple = ("beat",)
    PARTS: Dict[str, str] = {CANES: "transient", GARLAND: "beat"}

    def __init__(self, name: str, segment_name: str, listener: Any, leds: Any,
                 indexes: List[int], rgb_list: np.ndarray, infos: Dict[str, Any]) -> None:
        self.climbs: int = 0               # how many times the canes have climbed
        self.env: float = 0.0              # the punch, 0..1
        self._climb: float = 0.0           # displayed and wanted climb, in periods
        self._climb_goal: float = 0.0
        self._since_climb: float = 10.0
        self._since_white: float = 10.0
        self._flux_peak: float = ATTACK_FLOOR
        self._even: float = 1.0            # light of the even bulbs; the odd ones get the rest
        self._red = np.array(RED, dtype=np.float64)
        super().__init__(name, segment_name, listener, leds, indexes, rgb_list, infos)
        self.heard = Heard(self)
        self.clock = CastClock()
        n = max(1, self.nb_of_leds)
        self._white2d = np.zeros((n, 1), dtype=np.float64)
        self._white = self._white2d[:, 0]
        self._tint = np.zeros((n, 3), dtype=np.float64)

    # Geometry (bind time only) --------------------------------------------------------------
    def part_of(self, seg_id: str) -> str:
        entry = CAST_TOPOLOGY.get(seg_id)
        return _GROUP_PART.get(entry[0], "") if entry is not None else ""

    def on_bind(self) -> None:
        n = max(1, self.nb_of_leds)
        self._even_bulbs = np.zeros((n, 3), dtype=np.float64)
        self._odd_bulbs = np.zeros((n, 3), dtype=np.float64)
        rank = self._from_start.astype(np.intp)
        bulb = rank // BULB_PITCH
        lit = (rank % BULB_PITCH) < BULB_LEDS
        colors = np.array(BULBS)[bulb % len(BULBS)]
        self._even_bulbs[:] = colors * (lit & (bulb % 2 == 0))[:, None]
        self._odd_bulbs[:] = colors * (lit & (bulb % 2 == 1))[:, None]

    # State ----------------------------------------------------------------------------------
    def on_reset(self) -> None:
        self.heard.reset()
        self.clock.reset()
        self.climbs = 0
        self.env = 0.0
        self._climb = self._climb_goal = 0.0
        self._since_climb = self._since_white = 10.0
        self._flux_peak = ATTACK_FLOOR
        self._even = 1.0

    def _note_attack(self, dt: float) -> bool:
        """A jump of the sound in any range: what moves the canes while there is no kick."""
        flux = getattr(self.listener, "band_flux", None)
        if flux is None or len(flux) == 0:
            return False
        total = float(np.add.reduce(flux))
        self._flux_peak = max(ATTACK_FLOOR, total, self._flux_peak * math.exp(-dt * ATTACK_PEAK_DECAY_HZ))
        return total > ATTACK_FLOOR and total >= ATTACK_SHARE * self._flux_peak

    def on_frame(self, ctx: Any, dt: float) -> None:
        heard = self.heard
        heard.update()

        # Canes: a kick, or a note attack while the kick is away, climbs half a period.
        self._since_climb += dt
        self._since_white += dt
        self.env *= math.exp(-dt / KICK_DECAY_S)
        attack = self._note_attack(dt)
        if self._since_climb >= PUNCH_GAP_S:
            punch = 0.0
            if heard.hit:
                punch = 0.5 + 0.5 * heard.strength
            elif attack and (heard.drumless or not heard.knows):
                punch = SOFT_PUNCH
            if punch > 0.0:
                self.climbs += 1
                self._climb_goal += 0.5
                self._since_climb = 0.0
                if self._since_white >= WHITE_GAP_S:
                    self._since_white = 0.0
                    self.env = max(self.env, punch)
        self._climb += self.alpha(CLIMB_RATE_HZ) * (self._climb_goal - self._climb)
        if self._climb >= 1.0:              # a whole period is the same picture
            self._climb -= 1.0
            self._climb_goal -= 1.0

        # Garland: one swap per beat, or the slow timer when there is none.
        flux = getattr(self.listener, "band_flux", None)
        bass = float(flux[0] + flux[1]) if flux is not None and len(flux) >= 2 else 0.0
        energy = float(getattr(ctx, "energy", 0.5)) if ctx is not None else 0.5
        lock, pace = self.rhythm_lock, self.mood_pace
        if heard.no_beat:
            lock, bass, pace = 0.0, 0.0, pace * NO_BEAT_PACE
        self.clock.update(int(getattr(self.listener, "beat_count", 0)), lock, bass, energy, dt, pace)
        goal = 1.0 if self.clock.step % 2 == 0 else 0.0
        self._even += self.alpha(SWAP_RATE_HZ) * (goal - self._even)

    # Rendering ------------------------------------------------------------------------------
    def render_part(self, part: str, fx: Fixture, out: np.ndarray) -> None:
        a, b = fx.start, fx.stop
        if part == CANES:
            # a miniature pillar (studio, small profile) is too short for 24 LEDs: keep three pairs
            period = float(min(STRIPE_LEDS, max(4, (b - a) // 3)))
            # distance of every LED from the middle of the nearest white stripe, in LEDs
            t = self._white[a:b]
            np.subtract(self._from_start[a:b], self._climb * period - 0.5 + 0.25 * period, out=t)
            np.add(t, 0.5 * period, out=t)
            np.mod(t, period, out=t)
            np.subtract(t, 0.5 * period, out=t)
            np.abs(t, out=t)
            np.subtract(0.25 * period + 0.5, t, out=t)          # soft edge of one LED
            np.clip(t, 0.0, 1.0, out=t)
            # red + white share * (white at its level - red)
            level = 255.0 * (WHITE_REST + (1.0 - WHITE_REST) * self.env)
            np.subtract(level, self._red, out=self._scratch_color)
            np.multiply(self._white2d[a:b], self._scratch_color, out=out[a:b])
            np.add(out[a:b], self._red, out=out[a:b])
        elif part == GARLAND:
            np.multiply(self._even_bulbs[a:b], self._even, out=out[a:b])
            np.multiply(self._odd_bulbs[a:b], 1.0 - self._even, out=self._tint[a:b])
            np.add(out[a:b], self._tint[a:b], out=out[a:b])
        else:
            out[a:b] = 0.0
