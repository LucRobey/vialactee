# The full app: how its pages, Light Guard and the engine fit together

> **Location:** `docs/contracts/app_contract.md` (canonical for the folder `app/` and the saved setup)
> **Source files:** [`app/`](../../app/), [`light_guard/full_app.py`](../../light_guard/full_app.py), [`connectors/App_Door.py`](../../connectors/App_Door.py), [`core/AppCommands.py`](../../core/AppCommands.py), [`core/SetupStore.py`](../../core/SetupStore.py); scenes: [`core/SceneBook.py`](../../core/SceneBook.py), [`core/SceneShape.py`](../../core/SceneShape.py), [`core/SceneDraw.py`](../../core/SceneDraw.py), [`core/ScenePlay.py`](../../core/ScenePlay.py), [`core/SceneCommands.py`](../../core/SceneCommands.py)
> **Tests:** [`tests/test_full_app.py`](../../tests/test_full_app.py), and `python tools/app_trial.py` on a simulated NEBULA (about 1 minute); scenes: [`tests/test_scenes.py`](../../tests/test_scenes.py) and `python tools/scene_trial.py` (about 2 minutes)

---

## 1. Who does what

```
browser  --PIN-->  Light Guard :8020  --127.0.0.1:9012-->  engine (Main.py --light-guard)
```

| Part | Owns |
|---|---|
| `app/` | What is seen. Plain HTML, CSS and JavaScript modules: no build step, no npm, nothing from the internet |
| Light Guard | The files, the PIN, the light sent to the lamps (Preview Output), Master, Blackout, Plain light, the restart of the engine |
| Engine | Scenes, effects, music, and the saved setup |

Three rules follow:

1. **The page stays open without the engine.** `now.engine` is then `null`. Every page must accept it, and Master and Blackout must go on working.
2. **Light Guard never imports the engine**, and passes on what the app asks without reading it.
3. **One owner for the brightness.** No page and no engine action dims the show: Master is Light Guard's.

## 2. Addresses, under `http://<computer>:8020/app/`

| Address | PIN | Answer |
|---|---|---|
| the files | no | Only `.html .css .js .woff2 .svg` inside `app/` |
| `GET strips` | yes | Place of each strip, in the order of the lamps of the picture |
| `GET picture` | yes | 3 bytes R, G, B for each lamp: the last light sent, after Master, Blackout and the flash limit |
| `GET engine/state` | yes | `App_Door.app_state()`; 503 when the engine does not answer |
| `POST engine/do` | yes | `{"action", "payload"}`; answers `{"result", "state"}`. 2 MB at most |

Master, Blackout, Plain light, the Storage Places and Tap use the `/do` and `/state` of the phone page.
A question that reaches the engine more than 2 s late is refused (408), never done late.

**AXIOM-04:** `engine/state` is asked twice a second. A page that needs music faster than that asks for it at most 10 times a second. The preview does not come from the engine.

## 3. Add something

- **A page:** `app/pages/<name>.js` exports `open(box)`. It fills the box and may return `{update(now), close()}`. `update` runs at each answer, so it must not redraw a field in use. Put text typed by a person in the page with `textContent`, never inside HTML.
- **An action:** a new file `core/<Name>Commands.py` with `@router.register("app", "<action>")`, imported by `connectors/App_Door.py`. It returns `{"applied": True, ...}` or `{"applied": False, "message": "a sentence for a person"}`. The page calls `act('<action>', payload)`, which shows that sentence.
- **Something to read twice a second:** a key in `app_state()`. Keep it small. For more, make an action that answers it when asked.
- `core/Mode_master.py` is almost at the limit of AXIOM-07 (500 lines): new logic goes in new files.

## 4. The saved setup

`mode_master.setup` is one `SetupStore`: `config/setups/<profile>.json`, one for each chandelier, on that computer only (not in git).

- `get(section, default)` gives a copy. `save(section, value, made_from=revision)` writes everything or nothing. It raises `SetupError`, whose text is for a person.
- A page sends the `revision` it was made from. If another screen saved in the meantime, the save is refused.
- The section's owner checks its values, both when it saves and when it reads. A value it does not accept must never stop the show.

| Section | Owner | Holds |
|---|---|---|
| `scenes` | Scene Builder | The scenes made by a person: a list, in the order of the Scene List (section 5) |
| `combinations` | Scene Builder | Saved looks and rules that scenes pick (section 5) |
| `color_lists` | Scene Builder | Lists of colours made by a person (section 5) |
| `cue_lists` | Cue List | Cues, their fades and durations |
| `desk` | Decks | What the desk remembers: fade time and type |
| `chandelier` | Chandelier | Strips, wiring direction, zones |

The names are reserved. The shape of each value is written here by the part that builds it. Any other new section gets a row here first.
`config/storage_places.json` stays the list of scenes that come with the app. It is never written by it.

## 5. The shape of a scene

Read and checked by [`core/SceneBook.py`](../../core/SceneBook.py). A **scene** says what the algorithm may put on stage. A **look** is one draw from it: one effect on each strip.

**To name a scene from another section** (a cue, a deck), keep its `id`, never its name: a rename must not break it. `book.find(id)` answers `None` for a scene that was deleted. The scenes that come with the app (`config/storage_places.json`) have the id `place:<name>`, for example `place:Free`. Names are unique, those of the app included.

```json
{
  "id": "s-3f9a1c2b", "version": 4, "name": "Friday groove",
  "zones": [
    {"group": "orientation:vertical", "lock": "Power Bar", "cut": [3, 2, 2, 1]},
    {"group": "tier:canopy", "lock": null, "cut": [1, 0, 0, 0]},
    {"group": "rest", "lock": "Off", "cut": [1, 0, 0, 0]}
  ],
  "strip_effects": {"Rainbow": "normal", "Middle Bar": "often"},
  "room_effects": {"Mosaic": "rarely"},
  "refused": {"Middle Bar": ["tier:canopy"]},
  "combinations": ["c-77aa01bc"],
  "shares": {"mix": 60, "room": 40, "saved": 0},
  "colors": ["Cyberpunk", "l-5be01f3a"],
  "every": 80, "on_drop": false, "on_section": false,
  "no_flash": false, "fades": [],
  "max_effects": 3, "one_zone": 30,
  "lead": 1.55, "memory": 9, "repeat": 3.8, "free": 8,
  "settings": {"Power Bar": {"key": 0.5}}
}
```

| Field | Meaning |
|---|---|
| `version` | Counts the saves of this scene. A save made from an older version is refused, so two screens never overwrite each other |
| `zones` | In order. Each takes its strips among those still free; `rest`, always last, takes what is left. `lock`: this effect never changes there, `Off` keeps it dark, `null` lets the algorithm choose. `cut`: weights 0 to 5 of all together, left and right halves, inside and outside, each strip alone |
| `group` | A tag of the strips (`tier:canopy`), the id of a strip, or a zone of the section `chandelier`. Never one of luc's 11 strips by habit. A group with no strip on this chandelier is skipped |
| `strip_effects`, `room_effects` | The allowed effects, each with its chance: `rarely`, `normal`, `often`. An effect that is not there is refused |
| `refused` | Allowed in the scene, but not in these zones |
| `shares` | How often a look is a mix of strip effects, one room effect, or one saved look. 0 leaves that kind out |
| `colors` | Lists of colours drawn from: the name of one of the app, or the id of one in `color_lists`. Empty: the music decides |
| `every` | Seconds between two changes of look, 5 to 600 |
| `fades` | Transitions it may use. Empty: all. `no_flash` leaves out the sharp ones and the effects that flash |
| `max_effects` | Different effects at once, at most |
| `one_zone` | Percent of the changes that touch one zone only |
| `lead`, `memory`, `repeat`, `free` | Fine settings of the draw: weight of the music's energy, looks remembered, penalty of a repeat, percent of draws that ignore Rarely and Often in rules |
| `settings` | Settings of effects for this scene only, over those of the Effects page |

A **combination** is a saved look or a set of rules:

```json
{"id": "c-77aa01bc", "version": 1, "name": "Bars and stars", "kind": "look",
 "parts": [{"group": "orientation:vertical", "effect": "Power Bar"}, {"group": "rest", "effect": "Off"}]}
{"id": "c-0b12cd34", "version": 1, "name": "Zones differ", "kind": "rules", "twice": "never", "must": "",
 "rules": [{"a": "form:wave", "a_on": "", "verdict": "never", "b": "x:Power Bar", "b_on": "tier:canopy", "when": "same"}]}
```

`a`, `b` and `must` are an effect (`x:<name>`), a family (`form:<...>`, `lead:<...>`, the tags of `config/modes.json`), or `party` and `calm` (energy of 0.80 or more, 0.45 or less). `a_on` empty means anywhere. `verdict`: `never`, `rarely`, `often`, `always`. `when`: `same` look or `next` look. `twice`, the same effect on two zones: `yes`, `rarely`, `never`.

A **color list**: `{"id": "l-5be01f3a", "version": 1, "name": "Club", "colors": ["#00f0ff", "#ff0080", "#3c00b4", "#0064ff"]}`, always 4 colours.

### Play a scene

`core/ScenePlay.py` plays a scene on one set of segments with its own `TransitionService`. It knows nothing of the page, of `Mode_master`, or of the other deck.

- On stage today: `PanelCommands.start_storage_place(mode_master, name)` starts a scene or a place of the app, so the phone page and `ShowKeeper` need nothing new. The action `scene_play` with `{"id"}` does the same by id.
- The colours of a look travel in `TransitionOrders.palette`. The mood is one for the whole program: only the deck on stage may send them on.
- The page works on a draft and sends it whole: nothing reaches the lights before Save. A scene on stage follows its save at once. The addresses `#builder/<id>` and `#builder/new` open an editor.
