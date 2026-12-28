"""
config/room_bounds.py - Reads the physical room extent from the layout of the chandelier.

This is the OUTSIDE-the-wall adapter: it reads project configuration and hands plain
numbers to the transition sector (InstallationSnapshot.room_bounds), so the sector
itself never touches config files.
"""
import logging
from typing import Any, Dict, Optional, Tuple

from config.chandeliers import load_layout, strips_of

logger = logging.getLogger("room_bounds")


def compute_room_bounds(infos: Optional[Dict[str, Any]] = None) -> Optional[Tuple[float, float]]:
    """
    Returns (max_x, max_y) of the installation from the open chandelier,
    or None when it cannot be determined (callers keep their defaults).
    """
    try:
        segs = [strip for _, strip in strips_of(load_layout(infos if isinstance(infos, dict) else None))]
        max_x = 0
        max_y = 0
        for s in segs:
            x0, y0, size = s["start"]["x"], s["start"]["y"], s["size"]
            max_x = max(max_x, x0, x0 + size * s["step"]["x"])
            max_y = max(max_y, y0, y0 + size * s["step"]["y"])
        if not segs:
            return None
        return max(1, max_x), max(1, max_y)     # one strip alone has no height, or no width
    except Exception as e:
        logger.debug(f"Could not load dynamic room bounds: {e}")
        return None
