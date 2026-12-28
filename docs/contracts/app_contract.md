# The full app: how its pages, Light Guard and the engine fit together

> **Location:** `docs/contracts/app_contract.md` (canonical for the folder `app/` and the saved setup)
> **Source files:** [`app/`](../../app/), [`light_guard/full_app.py`](../../light_guard/full_app.py), [`connectors/App_Door.py`](../../connectors/App_Door.py), [`core/AppCommands.py`](../../core/AppCommands.py), [`core/SetupStore.py`](../../core/SetupStore.py)
> **Tests:** [`tests/test_full_app.py`](../../tests/test_full_app.py), and `python tools/app_trial.py` on a simulated NEBULA (about 1 minute)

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
| `GET engine/pictures` | yes | `Decks.pictures()`: 3 bytes for each lamp of Deck A, then of Deck B, before the crossfader. Asked at most 10 times a second |
| `POST engine/do` | yes | `{"action", "payload"}`; answers `{"result", "state"}`. 2 MB at most |

Master, Blackout, Plain light, the Storage Places and Tap use the `/do` and `/state` of the phone page.
A question that reaches the engine more than 2 s late is refused (408), never done late.

**AXIOM-04:** `engine/state` is asked twice a second. A page that needs music faster than that asks for it at most 10 times a second. Preview Output does not come from the engine; the previews of the two decks do.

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
| `scenes` | Scene Builder | The scenes made by a person: groups of strips, effects, chances, settings |
| `combinations` | Scene Builder | Which effects may play together |
| `color_lists` | Scene Builder | Lists of colours |
| `cue_lists` | Cue List | Cues, their fades and durations |
| `desk` | Decks | What the desk remembers: fade time and type |
| `chandelier` | Chandelier | Strips, wiring direction, zones |

The names are reserved. The shape of each value is written here by the part that builds it. Any other new section gets a row here first.
`config/storage_places.json` stays the list of scenes that come with the app. It is never written by it.

## 6. The decks and the Cue Lists

**Owners:** [`core/Decks.py`](../../core/Decks.py), [`core/CueList.py`](../../core/CueList.py), actions in [`core/DeskCommands.py`](../../core/DeskCommands.py). **Tests:** `tests/test_decks.py`, `tests/test_cue_list.py`, `python tools/desk_trial.py`.

Each deck has everything a scene needs: its segments with their effects, its transition sector, its mood. `Decks` mixes the two pictures into the one sent to the lamps. `mode_master.segments_list`, `transitions`, `mood`, `_storage_place` and `broken_effects` are those of **the deck on stage**; code that is about every deck goes through `for deck in mode_master.decks`.

`engine.desk`, twice a second:

| Key | Holds |
|---|---|
| `decks.A`, `decks.B` | `{scene, playing: [{effect, strips}]}` |
| `live` | `"A"` or `"B"`: the deck on stage. During a fade, the one that comes in |
| `position` | The crossfader: 0 is Deck A, 1 is Deck B |
| `fading`, `failed` | A fade goes on; why the scene asked for during a fade did not come |
| `fade`, `time` | The fade of the desk, for Auto Fade and a scene that is clicked |
| `cues` | `{list, name, cue, number, count, scene, running, paused, waits, left, held, note, changes}` |

`cues.waits`: this cue has no duration, Go is needed. `cues.left`: seconds. `cues.held`: Blackout or Plain light, the clock waits. `cues.changes` grows at each change of a list: then ask `cue_lists` again.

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
| `cue_pause`, `cue_go`, `cue_back` | | |

Section `cue_lists`:

```json
{"id": "u-1a2b", "version": 3, "name": "Evening", "loop": true,
 "cues": [{"id": "q-3c4d", "scene": "place:Free", "fade": "smooth", "duration": 600.0, "time": 2.0}]}
```

- `scene` is the **id** of a scene (section 5), so a renamed scene stays in its cues. A cue whose scene is gone is skipped.
- `duration` 0 waits for Go. It counts from the start of the fade. `time` is the fade, in seconds.
- `fade`: `smooth`, `soft` (any soft one), `any`, `cut`, or the name of a technique of the transition sector.

Section `desk`: `{"fade": "smooth", "time": 2.0}`.

The evening does not need a page: the list runs in the engine. Its place and its time left are in the show memory (`core/ShowKeeper.py`), so the same cue comes back after a crash. Light Guard tells the engine twice a second whether the show is hidden (`held`, in the question on port 9011).
