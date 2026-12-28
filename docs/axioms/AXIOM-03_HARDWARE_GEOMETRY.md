# AXIOM-03: Any Chandelier, Described in Its File, Wired Either Way

**Tier:** Tier 0 (Untouchable Golden Axiom)  
**Status:** Inviolable Law. Rewritten on 2026-12-28 with luc's go: it used to accept two chandeliers only, wired from the bottom up.  
**Enforcement:** `tests/governance/test_axiom_03_geometry.py`, `config/chandeliers.py`  

---

## 1. Specification

1. **One reader:**
   What a chandelier is (its strips, their places, their LEDs, their outputs, the way of the wire) comes only from `config/chandeliers.py`. It reads two sources, and nothing else reads them:
   - the drawing that comes with the app: `config/segments_full.json` and `config/segments_small.json`;
   - the drawing made on the Chandelier page: the section `chandelier` of `config/setups/<id>.json` ([shape](../contracts/app_contract.md)). It wins over the first.
2. **Nothing is written for one chandelier:**
   No effect, transition or page names a strip (`v1`, `h20`), a number of strips, a number of LEDs or a number of outputs. Who plays what is worked out from positions, in `utils/room.py`.
3. **Wired either way, seen one way:**
   A wire may start at either end of a strip. `config/chandeliers.py` marks with `flip` a standing strip wired from the top, and a lying strip wired from the right. `core/ChandelierSegments.py` is the only place of the engine that turns them over. For every effect and transition, LED 0 is **the lowest one** of a standing strip and **the leftmost one** of a lying strip. Changing the order anywhere else would corrupt gravity falls, waves and rain.
4. **The outputs are those of the wire:**
   `segs_1`, `segs_2`... hold the strips of each output of the controller, in the order of the wire. An output may be empty. Light Guard sends the picture in this order.
5. **A wrong file never stops the show:**
   A drawing that cannot be used is refused with a sentence for a person when it is saved. When it is read, the drawing that comes with the app plays instead.

---

## 2. Geometric Mapping Reference

```
Visual Top (Y = 0)
    ▲                                   wire from the top (step.y = 1): flip, turned over once
    │   LED 0 is the lowest one         wire from the bottom (step.y = -1): as it is
    │
Visual Bottom (Y grows downward)
```

A strip stands when it rises at about 53 degrees or more. Otherwise it lies.

---

## 3. Violation Conditions

- Reading `segments_*.json` or the section `chandelier` outside `config/chandeliers.py`.
- An effect that names a strip, or that only works with a given number of strips.
- Turning the LEDs of a strip over anywhere else than in `core/ChandelierSegments.py`.
- A number of LEDs in `HardwareFactory` or in Light Guard that does not come from the drawing.
