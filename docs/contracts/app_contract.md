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
| `POST engine/do` | yes | `{"action", "payload"}`; answers `{"result", "state"}`. 2 MB at most |

Master, Blackout, Plain light, the Storage Places and Tap use the `/do` and `/state` of the phone page.
A question that reaches the engine more than 2 s late is refused (408), never done late.

**AXIOM-04:** `engine/state` is asked twice a second. A page that needs music faster than that asks for it at most 10 times a second. The preview does not come from the engine.

## 3. Add something

- **A page:** `app/pages/<name>.js` exports `open(box)`. It fills the box and may return `{update(now), close()}`. `update` runs at each answer, so it must not redraw a field in use. Put text typed by a person in the page with `textContent`, never inside HTML.
- **An action:** a new file `core/<Name>Commands.py` with `@router.register("app", "<action>")`, imported by `connectors/App_Door.py`. It returns `{"applied": True, ...}` or `{"applied": False, "message": "a sentence for a person"}`. The page calls `act('<action>', payload)`, which shows that sentence.
- **Something to read twice a second:** a key in `app_state()`. Keep it small. For more, make an action that answers it when asked.
- `core/Mode_master.py` is almost at the limit of AXIOM-07 (500 lines): new logic goes in new files.

### The Music Analyser page

[`core/MusicView.py`](../../core/MusicView.py), [`core/SoundInput.py`](../../core/SoundInput.py), [`core/MusicCommands.py`](../../core/MusicCommands.py), `app/pages/music.js`, `app/river.js`.
Tests: [`tests/test_music_page.py`](../../tests/test_music_page.py), and `python tools/music_trial.py` in a real browser (about 3 minutes, needs `playwright`).

| Action | Payload | Answer |
|---|---|---|
| `music_heard` | `run`, `number`: those of the last answer | `pictures` since then (time, levels, beat, bar, hits), `signals` (all of `listener.signals`, `null` when not known), `next_beat`, `heard`, `energy`, `input` |
| `choose_sound_input` | `input`: `computer`, `aux`, `usb` or `started`; `name`: part of a device's name, or empty | `restart`: true when the engine starts again for it |
| `set_sound_delay` | `seconds`, 0 to 0.5 | Kept for the live input in use |

- The page asks 8 times a second. The engine keeps one line per picture, only while a page asks, so no beat is missed. The page shows a beat from `next_beat`, at its own moment, and not when the news arrives.
- The sound input is kept in `sound_input.json` (folder `config`), on that computer only: it belongs to the computer, not to the chandelier. It replaces what the program was started with, until the program is started with something else.
- From one live input to another, the input changes at once. To or from a sound with a delay (virtual cable, song file), the engine starts again.
- `app/signals.js` (meaning and score of each signal) is written by `python -m research.scoreboard.status`. A test fails when it is out of date.
- With a live input, `bar_position` is always 1 today. The page shows the place in the bar only when the music is known 5 s ahead.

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
