"""
transitions/catalog/one_strip_per_bar.py - One strip passes to the new look on the first beat of each bar.

The handler is the short crossfade of one strip; `transitions/walk.py` decides which strip and when. Chosen by the owner
on 2027-01-01 from the films of the choreography lab.
"""

from transitions.api import When
from transitions.catalog._common import TransitionFamily as F, TransitionSpec
from transitions.catalog.dual_fade import apply_dual_fade

SPEC = TransitionSpec(
    name="one_strip_per_bar",
    when=When(style=1),
    families=frozenset({F.STAGGERABLE}),
    duration=0.4,
    kind="strip_1d",
    handler=apply_dual_fade,
)
