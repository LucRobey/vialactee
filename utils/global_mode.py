"""
utils/global_mode.py - Spatial geometry and architectural role resolver for Global Modes.

Provides pre-allocated 2D room coordinates (x_norm, y_norm, altitude), strip-intrinsic
coordinates (u, u_center), and architectural roles ('pillar', 'bridge', 'canopy', or
'composite' in single-strip studio/test previews) so Global Modes can orchestrate all
the segments of any chandelier as a single cohesive instrument with zero runtime allocations.
The chandelier itself is described in utils/room.py.
"""

from typing import Optional, Sequence
import numpy as np

from utils.room import room_of

def normalize_segment_id(segment_name: str) -> str:
    """Extract canonical segment id (what follows "Segment ") from segment name."""
    raw = str(segment_name or "").strip()
    if raw.lower().startswith("segment "):
        raw = raw[8:].strip()
    elif raw.lower().startswith("segment_"):
        raw = raw[8:].strip()
    return raw.lower()


class SegmentSpatialProfile:
    """
    Pre-allocated spatial & architectural profile for a single segment inside a Global Mode.
    Zero heap allocations after initialization.
    """

    def __init__(
        self,
        segment_name: str,
        nb_of_leds: int,
        tags: Sequence[str] = (),
        orientation: Optional[str] = None,
        coords_array: Optional[np.ndarray] = None,
    ) -> None:
        self.nb_of_leds: int = max(0, int(nb_of_leds))
        n = max(1, self.nb_of_leds)
        self.seg_id: str = normalize_segment_id(segment_name)

        # Strip-intrinsic coordinates in [0, 1]
        self.u: np.ndarray = np.linspace(0.0, 1.0, n, dtype=np.float64)
        self.u_center: np.ndarray = np.abs(self.u * 2.0 - 1.0)

        # 2D room coordinates in [0, 1]
        self.x_norm: np.ndarray = np.zeros(n, dtype=np.float64)
        self.y_norm: np.ndarray = np.zeros(n, dtype=np.float64)
        self.altitude: np.ndarray = np.zeros(n, dtype=np.float64)

        # The middle of the chandelier, where the waves start, in the same coordinates
        self.middle_x: float = 0.5
        self.middle_y: float = 0.5

        # Architectural classification
        self.role: str = "composite"
        self.tier: str = "composite"
        self.half: str = "left"
        self.pillar_index: int = 0
        self.is_inner_pillar: bool = False

        # Composite slice boundaries (used when previewing in 1D mode_studio or unit tests)
        self.split_1: int = n // 3
        self.split_2: int = (2 * n) // 3

        self.bind(self.seg_id, orientation, tags, coords_array)

    def bind(
        self,
        seg_id: Optional[str] = None,
        orientation: Optional[str] = None,
        tags: Sequence[str] = (),
        coords_array: Optional[np.ndarray] = None,
    ) -> None:
        """Resolve or update role, tags, and 2D room coordinates in place."""
        if seg_id:
            self.seg_id = normalize_segment_id(seg_id)

        n = max(1, self.nb_of_leds)
        tag_set = {str(t) for t in (tags or ())}
        room = room_of(self.seg_id)
        self.middle_x, self.middle_y = room.middle
        place = room.places.get(self.seg_id)

        if place is not None:
            self.role, self.tier, self.half = place.role, place.tier, place.half
            self.pillar_index = place.column
            self.is_inner_pillar = place.inner
            idx = np.arange(n, dtype=np.float64)
            self.x_norm[:] = np.clip((place.x + idx * place.dx) / room.max_x, 0.0, 1.0)
            self.y_norm[:] = np.clip((place.y + idx * place.dy) / room.max_y, 0.0, 1.0)
        elif tag_set or orientation in ("vertical", "horizontal"):
            is_vert = (orientation == "vertical") or ("orientation:vertical" in tag_set)
            if is_vert:
                self.role = "pillar"
                self.tier = "pillar"
            elif "tier:canopy" in tag_set:
                self.role = "canopy"
                self.tier = "canopy"
            else:
                self.role = "bridge"
                self.tier = "low" if "tier:low" in tag_set else "mid"
            self.half = "right" if "half:right" in tag_set else "left"
            self.is_inner_pillar = "pos:inner" in tag_set
            self.pillar_index = 1 if self.is_inner_pillar else (3 if self.half == "right" else 0)
            self.x_norm[:] = self.u
            self.y_norm[:] = 1.0 - self.u if is_vert else 0.5
        else:
            # Studio / unit test preview: split strip into 3 architectural zones
            self.role = "composite"
            self.tier = "composite"
            self.half = "left"
            self.pillar_index = 1
            self.is_inner_pillar = True
            self.x_norm[:] = self.u
            self.y_norm[:] = 1.0 - self.u

        if coords_array is not None and len(coords_array) >= self.nb_of_leds and self.nb_of_leds > 0:
            self.x_norm[:self.nb_of_leds] = np.clip(coords_array[:self.nb_of_leds, 0] / room.max_x, 0.0, 1.0)
            self.y_norm[:self.nb_of_leds] = np.clip(coords_array[:self.nb_of_leds, 1] / room.max_y, 0.0, 1.0)

        if place is not None and room.is_row:           # nothing is higher: "up" becomes "to the right"
            np.subtract(1.0, self.x_norm, out=self.y_norm)
        elif place is not None and room.is_column:
            np.subtract(1.0, self.y_norm, out=self.x_norm)

        np.subtract(1.0, self.y_norm, out=self.altitude)
