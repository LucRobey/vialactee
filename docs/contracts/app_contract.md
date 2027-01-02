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
| the files | no | Only `.html .css .js .woff2 .svg .png` inside `app/` |
| `GET strips` | yes | Place of each strip, in the order of the lamps of the picture |
| `GET picture` | yes | 3 bytes R, G, B for each lamp: the last light sent, after Master, Blackout and the flash limit |
| `GET engine/state` | yes | `App_Door.app_state()`; 503 when the engine does not answer |
| `GET engine/pictures` | yes | `Decks.pictures()`: 3 bytes for each lamp of Deck A, then of Deck B, before the crossfader. Asked at most 10 times a second |
| `POST engine/do` | yes | `{"action", "payload"}`; answers `{"result", "state"}`. 2 MB at most |

Master, Blackout, Plain light, the Storage Places and Tap use the `/do` and `/state` of the phone page. Asking for Plain light ends Blackout.
`gave_up` in `/state`: the engine stopped 3 times in 5 minutes and stays stopped. The page then offers `/do {"restart": true}`.
A question that reaches the engine more than 2 s late is refused (408), never done late.

**AXIOM-04:** `engine/state` is asked twice a second. A page that needs music faster than that asks for it at most 10 times a second. Preview Output does not come from the engine; the previews of the two decks do.

## 3. Add something

The app has three places, and no more (owner, 2027-01-01). A new page goes inside one of them:

| Place | Pages (address) |
|---|---|
| **Tonight** | Scene List (`#scenes`), By hand (`#live`) |
| **Create** | Scenes, with the Combinations inside (`#builder`), Effects, Transitions, Colors |
| **Setup** | Sound and lamps (`#devices`), Chandelier (`#chandelier`), What it hears (`#music`) |

The guide opens over any page from the "?" at the top (`app/pages/guide.js`). The bottom line is the same everywhere. The names of the places are in `PLACES` of `app/main.js`.

- **A page:** `app/pages/<name>.js` exports `open(box)`. It fills the box and may return `{update(now), close()}`. `update` runs at each answer, so it must not redraw a field in use. Put text typed by a person in the page with `textContent`, never inside HTML.
- **An action:** a new file `core/<Name>Commands.py` with `@router.register("app", "<action>")`, imported by `connectors/App_Door.py`. It returns `{"applied": True, ...}` or `{"applied": False, "message": "a sentence for a person"}`. The page calls `act('<action>', payload)`, which shows that sentence.
- **Something to read twice a second:** a key in `app_state()`. Keep it small. For more, make an action that answers it when asked.
- `core/Mode_master.py` is almost at the limit of AXIOM-07 (500 lines): new logic goes in new files.

### When it comes up: the map of Create

[`core/WhenBook.py`](../../core/WhenBook.py), [`core/WhenCommands.py`](../../core/WhenCommands.py), [`core/Moment.py`](../../core/Moment.py), `app/when.js` (the words), `app/pages/when_map.js`, `builder_effects.js`, `builder_transitions.js`.
What a place does to the draw: [`transitions/when.py`](../../transitions/when.py). Tests: `tests/test_when_book.py`, `tests/test_when_page.py`, `tests/transitions/test_when.py`.

The **effect** says when it comes up, the **scene** says how much (Rarely, Normal, Often). A place is `{"style": -2..2, "moment": -1..1, "techno": null or -2..2}`.

| Action | Payload | Answer |
|---|---|---|
| `when_set` | `kind`: `effects` or `transitions`; `name`; `place`, or nothing for the first one | `place`, and `before`: send it back to undo. Counts from the next change, on both decks |
| `when_chances` | `style`, `moment` (-1, 0, 1) | `effects` and `transitions`: the share of each one with this music, if all may play |
| `effect_skip` | `effect` | Another look on stage without it, once |

- `engine.hears`, twice a second: `{style, moment, counts}`, or `null` in a silence. `moment` is `null` during the first 20 seconds. `counts` is false when the music was switched off in the draw.
- `engine.desk.decks.<A or B>.playing` says for each effect its place (`when`) and if it is `fixed`: the scene names it there, so its place did not count and Adjust would change nothing. Neither is there when a person chose the look by hand.
- The pictures of the cards are in `app/films/`, made by `python tools/make_films.py`. Run it again after adding an effect or a transition.

### The page What it hears

[`core/MusicView.py`](../../core/MusicView.py), [`core/SoundInput.py`](../../core/SoundInput.py), [`core/MusicCommands.py`](../../core/MusicCommands.py), `app/pages/music.js`, `app/river.js`.
Tests: [`tests/test_music_page.py`](../../tests/test_music_page.py), and `python tools/music_trial.py` in a real browser (about 3 minutes, needs `playwright`).

| Action | Payload | Answer |
|---|---|---|
| `music_heard` | `run`, `number`: those of the last answer | `pictures` since then (time, levels, beat, bar, hits), `signals` (all of `listener.signals`, `null` when not known), `next_beat`, `heard`, `energy`, `input` |
| `choose_sound_input` (page Sound and lamps) | `input`: `computer`, `aux`, `usb` or `started`; `name`: part of a device's name, or empty | `restart`: true when the engine starts again for it |
| `set_sound_delay` | `seconds`, 0 to 0.5 | Kept for the live input in use |

- The page asks 8 times a second. The engine keeps one line per picture, only while a page asks, so no beat is missed. The page shows a beat from `next_beat`, at its own moment, and not when the news arrives.
- The sound input is kept in `sound_input.json` (folder `config`), on that computer only: it belongs to the computer, not to the chandelier. It replaces what the program was started with, until the program is started with something else.
- From one live input to another, the input changes at once. To or from a sound with a delay (virtual cable, song file), the engine starts again.
- `app/signals.js` (meaning and score of each signal) is written by `python -m research.scoreboard.status`. A test fails when it is out of date.
- `bar_position` is 0, not known, for the first beats of the music. The page then shows no place in the bar.

### The page Sound and lamps

`app/pages/devices.js` with `devices_input.js` (the sound), `devices_output.js` and `devices_check.js` (the lamps), and `app/sound.js`, shared with What it hears.
Tests: `tests/test_patch_page.py`, `python tools/patch_trial.py`, and `python tools/devices_trial.py` in a real browser (needs `playwright`).

The only page where the sound input, the controller and the LEDs are chosen. The left half talks to the engine (`music_heard`, `choose_sound_input`). The right half talks only to Light Guard, so it works while the engine is stopped:

| Address of Light Guard | Answer |
|---|---|
| `GET /patch/lists` | The controllers, the LEDs, and how many LEDs each output takes |
| `GET /patch/state` | `kept`: the saved choice; `patch`: the one on the lamps; `trying`: a check goes on; `most`: LEDs of the chandelier on each output |
| `POST /patch/do` | `{"action", "patch"}`: `look` (is it good, its universes), `try`, `colours`, `keep`, `cancel`, `here`; or `{"search": true}` |

- Nothing is written before `keep`. During a check, only the screen that does it says `here`: without it for 3 minutes, the old light comes back.
- The state of the phone page has `simulated`: true when no controller is used, so a missing answer is not a fault.
- `/patch` was a page of its own. It now leads here.

## 4. The saved setup

`mode_master.setup` is one `SetupStore`: `config/setups/<id>.json`, one for each chandelier, on that computer only (not in git). The file `open.txt` beside them holds the id of the open one.

- `get(section, default)` gives a copy. `save(section, value, made_from=revision)` writes everything or nothing. It raises `SetupError`, whose text is for a person.
- A page sends the `revision` it was made from. If another screen saved in the meantime, the save is refused.
- The section's owner checks its values, both when it saves and when it reads. A value it does not accept must never stop the show.

| Section | Owner | Holds |
|---|---|---|
| `scenes` | Create | The scenes made by a person: a list, in the order of the Scene List (section 5) |
| `combinations` | Create | Saved looks and rules that scenes pick (section 5) |
| `color_lists` | Create | Lists of colours made by a person (section 5) |
| `when` | Create | Only the places that a person moved: `{"effects": {"Power Bar": {"style": 1, "moment": 1}}, "transitions": {}}` |
| `cue_lists` | Cue List | Cues, their fades and durations |
| `desk` | Decks | What the desk remembers: fade time and type |
| `chandelier` | Chandelier | Its name, its strips, its zones (section 6) |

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
| `colors` | Lists of colours drawn from: the name of one of the app, or the id of one in `color_lists`. Empty: the music decides. With a list, the effects with the tag `color:own-hue` are kept out |
| `every` | Seconds between two changes of look, 5 to 600 |
| `fades` | Transitions it may use. Empty: all. `no_flash` leaves out the sharp ones and the effects that flash. An effect kept out by `no_flash` or by `colors` never plays, also from a `lock` (the algorithm then chooses for that zone) or a saved look |
| `max_effects` | Different effects at once, at most |
| `one_zone` | Percent of the changes that touch one zone only |
| `lead`, `memory`, `repeat`, `free` | Fine settings of the draw: weight of the style and energy of the music, looks remembered, penalty of a repeat, percent of draws that ignore Rarely and Often in rules |
| `settings` | Settings of effects for this scene only, over those of the Effects page |

A **combination** is a saved look or a set of rules:

```json
{"id": "c-77aa01bc", "version": 1, "name": "Bars and stars", "kind": "look",
 "parts": [{"group": "orientation:vertical", "effect": "Power Bar"}, {"group": "rest", "effect": "Off"}]}
{"id": "c-0b12cd34", "version": 1, "name": "Zones differ", "kind": "rules", "twice": "never", "must": "",
 "rules": [{"a": "form:wave", "a_on": "", "verdict": "never", "b": "x:Power Bar", "b_on": "tier:canopy", "when": "same"}]}
```

`a`, `b` and `must` are an effect (`x:<name>`), a family (`form:<...>`, `lead:<...>`, the tags of `config/modes.json`), or `party` and `calm` (placed on the strong side or the calm side of the map, section 3). `a_on` empty means anywhere. `verdict`: `never`, `rarely`, `often`, `always`. `when`: `same` look or `next` look. `twice`, the same effect on two zones: `yes`, `rarely`, `never`.

A **color list**: `{"id": "l-5be01f3a", "version": 1, "name": "Club", "colors": ["#00f0ff", "#ff0080", "#3c00b4", "#0064ff"]}`, always 4 colours.

### Play a scene

`core/ScenePlay.py` plays a scene on one set of segments with its own `TransitionService`. It knows nothing of the page, of `Mode_master`, or of the other deck.

- Each deck plays its own scene. The action `scene_play` with `{"id"}` brings a scene on stage with the fade of the desk. The phone page and `ShowKeeper` start it by name, with `PanelCommands.start_storage_place`.
- The colours of a look travel in `TransitionOrders.palette`, to the mood of the same deck.
- The page works on a draft and sends it whole: nothing reaches the lights before Save. A scene on stage follows its save at once. The addresses `#builder/<id>` and `#builder/new` open an editor.

## 6. The chandelier

One reader: [`config/chandeliers.py`](../../config/chandeliers.py) (AXIOM-03). `full` and `small` come with the app. The others are `chandelier-1`, `chandelier-2`... Each one has its own setup, so its own scenes.

```json
{"name": "Bar", "version": 3, "strips": [
   {"id": "left", "lamps": 60, "x": 0, "y": 60, "angle": 90, "output": 1},
   {"id": "top", "lamps": 100, "x": 0, "y": 0, "angle": 0, "output": 1}],
 "zones": [{"id": "z1", "name": "Pillars", "color": "#ffb000", "start": true, "strips": ["left"]}], "zones_made": 1}
```

| Field | Meaning |
|---|---|
| `version` | Counts the saves. A save made from an older version is refused |
| `strips` | In the order of the wire on each output |
| `x`, `y`, `angle` | The first LED of the wire, and where the wire goes: 0 to the right, 90 up. 1 is the space between two LEDs, and `y` grows downward |
| `output` | 1 to 16. An output may be left out |
| `zones` | `id` never changes and is never used again (`zones_made` counts them), the name may change. A strip may be in several zones, or in none. A zone may be empty. `start`: new scenes start with this zone |

**What the rest of the engine reads:**

- `mode_master.chandelier_zones()`: the zones above.
- `segment.tags` and `segment.orientation`: on every chandelier, from the positions. A tag may have no strip: skip that group, never fail.
- `utils.room.room_of(id)` and `cast_of(id)`: the size and the middle of the room, and the role of each strip for the room effects.
- The coherence zones `pillars` and `horizontals` exist when the chandelier has standing and lying strips.

**What the page asks** ([`core/ChandelierCommands.py`](../../core/ChandelierCommands.py)): `chandelier`, `chandelier_check`, `chandelier_save`, `chandelier_new`, `chandelier_open`, `chandelier_remove`.

- Saving only the name or the zones changes them at once.
- Saving other strips, or opening another chandelier, **starts the engine again** (about 5 seconds, with plain light). Each chandelier comes back with its own last scene and new effects (`scenes` in the show memory). One that has none takes the scene of the same name. Do not keep the only copy of something in the engine's memory.
- Light Guard looks at the drawing twice a second and follows by itself: the lamps, the preview, the patch.

| Address of Light Guard | Answer |
|---|---|
| `GET limits` | What the controller of the page Sound and lamps takes: `{"controller", "outputs", "lamps"}`, the last one for each output |
| `POST show` | `{"strip": "left"}` lights this strip alone for a few seconds, its first LED green and its last one red. Answers `{"why_not"}` |

## 7. The decks and the Cue Lists

**Owners:** [`core/Decks.py`](../../core/Decks.py), [`core/CueList.py`](../../core/CueList.py), actions in [`core/DeskCommands.py`](../../core/DeskCommands.py). **Tests:** `tests/test_decks.py`, `tests/test_cue_list.py`, `python tools/desk_trial.py`.

Each deck has everything a scene needs: its segments with their effects, its transition sector, its mood. `Decks` mixes the two pictures into the one sent to the lamps. `mode_master.segments_list`, `transitions`, `mood`, `_storage_place` and `broken_effects` are those of **the deck on stage**; code that is about every deck goes through `for deck in mode_master.decks`.

`engine.desk`, twice a second:

| Key | Holds |
|---|---|
| `decks.A`, `decks.B` | `{scene, playing: [{effect, strips, fixed, when}]}` |
| `live` | `"A"` or `"B"`: the deck on stage. During a fade, the one that comes in |
| `position` | The crossfader: 0 is Deck A, 1 is Deck B |
| `fading`, `failed` | A fade goes on; why the scene asked for during a fade did not come |
| `fade`, `time` | The fade of the desk, for Auto Fade and a scene that is clicked |
| `cues` | `{list, name, cue, number, count, scene, running, paused, waits, left, held, note, changes}` |

`cues.waits`: this cue has no duration, Go is needed. `cues.left`: seconds. `cues.held`: Blackout or Plain light, the clock waits. A list that ended has no `cue`: Run starts it from its first one. `cues.changes` grows at each change of a list: then ask `cue_lists` again.

| Action | Payload | Does |
|---|---|---|
| `deck_play` | `{scene}` | Brings a scene on stage with the fade of the desk. Pauses the Cue List |
| `deck_load` | `{deck, scene}` | Prepares a scene on a deck. On the deck on stage it also pauses the list |
| `deck_new_look` | `{deck}` | Other effects of the same scene |
| `deck_fade` | `{deck?}` | Brings a deck on stage; without `deck`, the other one |
| `deck_position` | `{position}` | The crossfader by hand: a plain mix |
| `desk_set` | `{fade?, time?}` | Keeps the fade of the desk |
| `cue_lists` | | `{lists, changes}` |
| `cue_list_save` | `{list}` | Saves one list and answers it as kept, with the ids it gave. An old `version` is refused |
| `cue_list_delete` | `{list}` | |
| `cue_run` | `{list?, cue?}` | Run or Resume. Without ids, from where it was |
| `cue_pause`, `cue_go`, `cue_back` | | A second `cue_go` within 1 s does nothing: it is a double click |

Section `cue_lists`:

```json
{"id": "u-1a2b", "version": 3, "name": "Evening", "loop": true,
 "cues": [{"id": "q-3c4d", "scene": "place:Free", "fade": "smooth", "duration": 600.0, "time": 2.0}]}
```

- `scene` is the **id** of a scene (section 5), so a renamed scene stays in its cues. A cue whose scene is gone is skipped. When the cue that plays is deleted, the next one starts.
- `duration` 0 waits for Go. It counts from the start of the fade. `time` is the fade, in seconds.
- `fade`: `smooth`, `soft` (any soft one), `any`, `cut`, or the name of a technique of the transition sector.

Section `desk`: `{"fade": "smooth", "time": 2.0}`.

The evening does not need a page: the list runs in the engine. Its place and its time left are in the show memory (`core/ShowKeeper.py`), so the same cue comes back after a crash. After more than 5 minutes, or a stop on purpose, only the last scene of each chandelier and the Master stay (`show_memory.new_evening`). Light Guard tells the engine twice a second whether the show is hidden (`held`, in the question on port 9011).

## 8. The light played by hand (Live page)

**Owner:** [`core/ByHand.py`](../../core/ByHand.py), actions in [`core/LiveCommands.py`](../../core/LiveCommands.py), page `app/pages/live.js`. **Tests:** `tests/test_live.py`, `python tools/live_trial.py` (in a real browser, needs `playwright`; about 15 minutes, `--quick` about 5).

From the first touch, the deck on stage is in the hands of a person: `deck.by_hand` is not `None`, `deck._storage_place` is `""`, no look changes by itself, and a Cue List that runs is paused. The other deck is not touched. It ends when a scene starts on that deck, whoever asked for it.

| Action | Payload | Does |
|---|---|---|
| `live_effect` | `{effect, strips}` | This effect on these strips (ids), at once. A room effect takes every strip |
| `live_colors` | `{colors}` | The name of a list of the app, the id of one made by a person, or `""`: the music chooses |
| `live_hold` | | Keeps the look of now |
| `live_back` | | The Cue List that it paused goes on from its cue; without one, the scene of before comes back |

`engine.live`, twice a second: `{on, color}`. `engine.desk.decks.<A or B>.by_hand` says it for each deck. What a person chose is in the show memory, so it comes back after a crash.
An effect with the tag `color:own-hue` (`config/modes.json`) does not follow the colours: the page says so.
