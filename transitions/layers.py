"""
transitions/layers.py - Narrows a compiled coherence policy to the layers of a Storage Place.

The rules file is compiled first, whole, then narrowed here. Filtering the mode list before
compiling would reject any rule that names a mode the place leaves out.

- A named effect is pinned: it leaves the draw, and never counts in maxDifferentModes.
- An AUTO layer keeps the zone groupings, cut again at the layer's edges, and draws only in its list.

Strictly sealed: zero file I/O, zero external imports. Runs when a place starts, never per frame.
"""

from dataclasses import replace
from typing import Dict, List, Optional, Sequence, Tuple

from transitions.api import LayerSpec, PolicyError, SegmentDescriptor
from transitions.policy import CompiledGrouping, CompiledPolicy, evaluate_rule


def _check(policy: CompiledPolicy, layers: Sequence[LayerSpec], playable: Dict[str, frozenset]) -> Dict[str, int]:
    """Return {segment id: layer index}, or raise PolicyError saying what is wrong."""
    owner: Dict[str, int] = {}
    for index, layer in enumerate(layers):
        for sid in layer.segments:
            if sid not in playable:
                raise PolicyError(f"Layer names an unknown segment '{sid}'")
            if sid in owner:
                raise PolicyError(f"Segment '{sid}' is in two layers")
            owner[sid] = index
            for name in (layer.effect,) if layer.effect else layer.allowed:
                if name not in playable[sid]:
                    raise PolicyError(f"Effect '{name}' cannot play on segment '{sid}'")
    missing = [sid for sid in policy.segment_ids if sid not in owner]
    if missing:
        raise PolicyError(f"No layer covers: {', '.join(missing)}")
    return owner


def apply_layers(
    policy: CompiledPolicy,
    layers: Sequence[LayerSpec],
    segments: Sequence[SegmentDescriptor],
) -> CompiledPolicy:
    """Return `policy` narrowed to `layers`; unchanged when there are none. Raises PolicyError."""
    if not layers:
        return policy
    playable = {sid: frozenset(policy.mode_names) for sid in policy.segment_ids}
    for s in segments:
        sid = policy.segment_name_to_id.get(s.name)
        if sid is not None and s.available_modes:
            playable[sid] = playable[sid] & frozenset(s.available_modes)
    owner = _check(policy, layers, playable)
    fixed = {sid: layer.effect for layer in layers if layer.effect for sid in layer.segments}

    def narrow(grouping: CompiledGrouping) -> CompiledGrouping:
        groups: List[Tuple[str, ...]] = []
        allowed: List[Tuple[str, ...]] = []
        for group, base in zip(grouping.groups, grouping.allowed_modes_per_group):
            for index in dict.fromkeys(owner[sid] for sid in group):
                layer = layers[index]
                if layer.effect:
                    continue
                groups.append(tuple(sid for sid in group if owner[sid] == index))
                # A list is the person's word: rules steer the draw inside it, they never empty it.
                allowed.append(tuple(m for m in policy.mode_names if m in layer.allowed) if layer.allowed else base)
        return replace(grouping, groups=tuple(groups), allowed_modes_per_group=tuple(allowed))

    zones = {
        name: replace(zone, groupings=tuple(narrow(g) for g in zone.groupings))
        for name, zone in policy.zones.items()
    }
    whole: Optional[CompiledGrouping] = narrow(policy.whole) if policy.whole is not None and len(layers) == 1 and not fixed else None
    # Lists with nothing in common need one effect each, whatever the usual limit.
    auto_layers = sum(1 for layer in layers if not layer.effect)
    settings = replace(policy.settings, max_different_modes=max(policy.settings.max_different_modes, auto_layers))
    # A rule the named effects already break would forbid every draw on the other layers.
    rules = tuple(r for r in policy.rules if not (r.is_forbid and evaluate_rule(r, fixed)))
    return replace(policy, settings=settings, zones=zones, rules=rules, whole=whole, fixed=fixed)
