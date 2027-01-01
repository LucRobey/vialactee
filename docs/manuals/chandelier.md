# The Chandelier page

> **Location:** `docs/manuals/chandelier.md`
> **Source files:** [`app/pages/chandelier.js`](../../app/pages/chandelier.js), [`app/pages/chandelier_map.js`](../../app/pages/chandelier_map.js), [`core/ChandelierCommands.py`](../../core/ChandelierCommands.py), [`config/chandeliers.py`](../../config/chandeliers.py), [`light_guard/chandelier.py`](../../light_guard/chandelier.py)
> **Shape of the saved drawing:** [app contract, section 6](../contracts/app_contract.md)

Open the app, then **Setup**, **Chandelier**. The page describes the strips as they hang, seen from the front, so that every effect lights the right place. Any number of strips, in any direction, wired from either side.

## 1. Fixtures

1. **+ Add a strip**, then type its number of LEDs. **Copy** makes the same one again.
2. Drag it to its place. Its ends go in line with the ends of the others. The arrow keys move it by 1 LED, or 10 with Shift.
3. **Turn** turns it by 90 degrees. **Angle** takes any number: 0 goes to the right, 90 goes up.
4. The **white ring** is the first LED, where the wire comes in. **Swap the ends** if the wire comes from the other side.
5. **Wire:** the output of the controller, and the order of the strips on it. The dotted line shows the way of the wire.
6. **Save.** The lamps show plain light for a few seconds, then the show comes back on the new strips.
7. **Show it on the lamps** lights this strip alone, for 6 seconds: its first LED is green, its last one red, the others white. If another strip lights, correct the order or the output. If green and red are at the wrong ends, press Swap the ends.

Nothing changes on the lamps before Save. The drawing you are changing stays if you go to another page.

The page says when the controller of the page Sound and lamps cannot take all the LEDs. The others stay dark.

## 2. Zones

A zone is a group of strips with a name: scenes give an effect to a zone. Press **+ Add a zone**, then click the strips on the drawing. A strip may be in several zones. The page also suggests zones from the positions (standing, top, left...).

**New scenes start with this zone** puts it in every new scene. Zones and names change at once, without plain light.

## Another chandelier

**Another chandelier...** shows all those of this computer. Each has its own zones and its own scenes. A new one starts with one strip of 60 LEDs, or with an example of 14 strips. The two that come with the app cannot be removed. One that you remove is set aside in the folder of the setups, with its scenes, not deleted.

A chandelier chosen with `--profile` when Light Guard starts stays open: the page cannot open another one.

## For developers

`python tools/chandelier_trial.py` draws a strip of 60 LEDs and a chandelier of 6 strips on the simulated NEBULA, plays every effect on both, and checks which LEDs are lit (about 5 minutes, `--quick` for 1).
