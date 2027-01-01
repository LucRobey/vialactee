"""The shared parts of the modes that show who is playing. They live in modes/Kit_mode_base.py since 2027-01-01, when the first
modes that use them entered the show; the lab keeps this name for its own modes."""
from modes.Kit_mode_base import (  # noqa: F401
    AutoRange,
    BASS,
    DRUMS,
    Ears,
    Floor,
    Hold,
    KitMode,
    OTHER,
    PUNCH_GAP_S,
    Ration,
    SILENCE_RATE_HZ,
    VOICE,
    WHITE,
    chord_colours,
    chord_parts,
    clamp,
    follow,
    hue_colour,
    is_live,
)
