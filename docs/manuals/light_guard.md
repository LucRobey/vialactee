# Light Guard

A small program, separate from the app, and the only one that sends light to the
lamps by Art-Net. When the app is stuck or stops, Light Guard goes on.

The app gives its pictures to Light Guard, on the same computer. Light Guard sends
the light 40 times per second, by its own clock.

## Use it

On Windows, double-click `start_show.bat`. It starts Light Guard, which starts the app.
It uses the Python in the folder `.venv` of the project if there is one.
Options go to the app: `start_show.bat --song "Palladium.mp3" --loop`. Elsewhere:

    python -m light_guard --app --song "Palladium.mp3" --loop

To start the app yourself, use two windows, Light Guard first:

    python -m light_guard
    python Main.py --light-guard

The keys work only in the Light Guard window, after a click in it:

| Key | What it does |
|---|---|
| `B` | Blackout: every lamp off at once. Again to come back |
| `P` | Plain light instead of the show. Again to come back. During Blackout: ends it, with plain light |
| `T` | Lamp test: red, green, blue, then one light that walks along all the lamps. Again to stop |
| `+` `-` | Brightness, by steps of 5%, never above the limit |
| `R` | Start the app again now, also after it stopped too often |
| `Ctrl+C` | Stop Light Guard and the app. The lamps go dark |

## The page for the phone

The Light Guard window shows an address and a PIN. Open the address on a phone that is on the
same Wi-Fi as the computer, and enter the PIN once: the phone is remembered for 30 days.
The first time, Windows asks if Python may use the network: say yes for private networks.

| On the page | What it does |
|---|---|
| The band at the top | The light sent to the lamps now, made brighter to be seen |
| Storage Places | Starts one, from the next beat. It also ends Plain light, but not Blackout |
| Master | The brightness, never above the limit |
| Tap | Press in time with the music, 4 times or more. `Auto` goes back to the beat that the app finds. Only there with live sound (`python Main.py --light-guard --mic`) |
| Start the show again | Only there after the app stopped too often |
| Plain light, Blackout | As the keys. They work, with Master, even when the app is stuck |
| Sound heard | The app receives sound, and not only silence |
| Lamps answering | The controller answers on the network. If not, the page says so in less than 10 s. **It cannot see a strip that is unplugged from the controller**: Art-Net does not tell |

When the page cannot know something, it says "unknown".

To change the PIN, delete the file `page_pin.json` in the `config` folder and start Light Guard again. Every phone must
then enter the new one. The page is not encrypted: do not put it on the Wi-Fi of the guests.
The PIN protects this page only: do not turn on `startServer` in `config/app_config.json` in
public, because the old web app has no PIN.

## The full app

Double-click `try_the_app.bat` to open it: it starts Light Guard and the app with the sound of this computer, and opens the
browser. Until a controller is chosen in Sound and lamps, the light goes to simulated lamps. `try_the_app.bat --live aux` or
`--live usb` takes another input.

The Light Guard window also shows the address of the full app: the same one, followed by `/app/`. It has
the same PIN and works on a computer or a phone. It shows the real light in Preview Output, and has the
Storage Places, `New look` (other effects from the next beat), Tap, Master and Blackout. If the engine
stops, the page says so and comes back by itself. It has three places: **Tonight** (Scene
List, By hand), **Create** (Scenes, Effects, Transitions, Colors) and **Setup** (Sound and lamps, [Chandelier](chandelier.md),
What it hears). The "?" at the top explains each page. The simple page above stays, for the phone.

## Sound and lamps: choose the controller and the LEDs

Open **Setup**, then **Sound and lamps** in the full app, or at the bottom of the phone page. Its left side chooses the sound
input. The right side is about the lamps. Do it once, when they are installed. The old address `/patch` opens it too.

1. **Controller:** press Search, or choose it in the list. Search only finds controllers whose
   address is in the same network as the computer. Otherwise, type the address in Deep settings.
   **Simulated lamps** sends the light to this computer only.
2. **LEDs:** their type, the same on all outputs. Their number is in Deep settings.
3. **On the controller's own page:** Deep settings shows what to choose there. Art-Net cannot do it.
4. **Check the lamps:** the lamps show one colour, and you say which one you see. The page finds the
   colour order from your answers, whatever the controller corrects itself. Then the first LED
   is green and the last one red, to check the number of LEDs.

During the check the show stops. Blackout, the brightness limit and the flash limit still work.
Nothing is saved before the end: "Stop the check", another page, a restart, or a phone that is gone for 3
minutes bring the old patch back.

The choice is kept in the file `patch.json` of the `config` folder, on this computer only, and wins over the same
settings of `config/light_guard.json`. Delete it to go back to them. The brightness limit
is not on this page: it is only in the file.

An output takes at most the lamps that the chandelier has on it. When the chandelier changes on
[its page](chandelier.md), the patch follows: each output gets all its lamps, up to what the
controller takes. A shorter number plays the first lamps.

To try it without lamps, two windows:

    python tools/simulated_strips.py
    python -m light_guard

To see the lamps without any hardware, open the [fake controller](fake_controller.md)
in another window. A full chandelier needs 9 universes:

    python tools/fake_controller --universes 1-9

## What the lamps do

| When | The lamps |
|---|---|
| No app yet | Plain light |
| The app is stuck or stops | Hold the last picture 2 s, then fade to plain light in 3 s |
| The app comes back | Fade to the show in 1 s. If it was away less than 2 s, nothing is seen |
| A second app starts | No change: it is refused while the first one plays |
| A second Light Guard starts | No change: it stops with a message |
| An effect is stuck | As above: hold, then plain light, then the show without this effect |
| The app stops 3 times in 5 minutes | Plain light until you press `R`, or **Start the show again** on the page |
| Light Guard itself dies | What the controller is set to do. Light Guard cannot decide it |

## Automatic restart

Only when Light Guard started the app (`start_show.bat` or `--app`):

- The app starts again when it stops, or when no picture comes for 2 seconds. Everything
  it had opened is closed first.
- The same Storage Place comes back, with the same effects, and HOLD if it was on.
  The effects stay for 10 seconds, then the show goes on as usual.
- An effect that was stuck is left out until you stop Light Guard with `Ctrl+C`.
- `start_show.bat` starts Light Guard again if it stops by itself. Blackout, plain light and
  the brightness are remembered. After more than 5 minutes, or after `Ctrl+C`, it is a new evening:
  only the last scene and the brightness come back. A brightness of 0 does not.
- What the app printed is in `show_memory/app_output.txt`, and its log in `vialactee.log`.

To start everything with Windows, put a shortcut to `start_show.bat` in the folder that
opens with `Win+R`, `shell:startup`. Closing the window closes everything, but the lamps
then keep what the controller decides: prefer `Ctrl+C`.

## Flash limit

Light Guard never shows more than 3 flashes in any second on the whole picture, whatever
the effect, the keys or the restarts do. When 3 are used up, the lamps wait at their low
level until a second has passed. A light that runs along the strips is not touched, because
only a few lamps change at a time.

It follows the average of all the lamps, and also each lamp: at most a fifth of them may pass
3 together. The public rule (WCAG 2) allows a quarter. This is a limit on flashes, not a
promise that the light is safe for everyone: always warn the public.

## Settings

In `config/light_guard.json`, read when Light Guard starts:

| Setting | Meaning |
|---|---|
| `controller_ip` | address of the controller; `127.0.0.2` is the fake one |
| `send_from` | address of the network card to use, or `auto` |
| `first_universe` | universe of the first lamp, as the controller numbers it. Each output then starts its own universe, right after the one before. Or a list with the first universe of each output: `[1, 5]` |
| `connected_lamps` | `"all"`, or how many lamps are really on each output. `[180]` is a spare strip of 180 lamps on output 1: it plays the first 180 lamps of the show |
| `colour_order` | order of the colours in the lamps: `"RGB"`, `"GRB"`... With a `W` (`"GRBW"`) for lamps with white |
| `sync_to` | `"nobody"`, or the address that gets ArtSync, usually the one of every machine (`192.168.1.255`). Only if the controller needs it |
| `brightness` | brightness at the start, in % |
| `brightness_limit` | the brightness that nobody can pass, in %. Before you raise it, check what the power supply and the place allow |
| `page_port` | the last part of the page's address |
| `plain_light` | red, green and blue of the plain light, before brightness |

The number of lamps comes from [the drawing of the chandelier](chandelier.md): the one opened last
in the app, or the one of `--profile`. Light Guard follows a new drawing without stopping. If the lists
of `first_universe` and `connected_lamps` do not fit it, they are not used.

Light Guard is the only one that dims: with `--light-guard` the app starts at 100% and
its own `luminosity` setting is not used. Moving the brightness on the app's web page
still dims the picture before Light Guard, but it cannot pass the limit.

## Real lamps

1. Connect the PC and the controller by cable. Give the PC a fixed address that starts
   like the one of the controller, for example `192.168.1.10` for `192.168.1.20`.
2. On the page of the controller: Art-Net, the type of the strip, the number of lamps on
   each output, and **no** colour or brightness correction. Give output 1 the first
   universe. Each output needs one universe per 170 lamps (128 lamps with white).
   A MADRIX NEBULA writes universe 1 on its page for Art-Net 0, so the app starts it at 0. Look at
   both ports there: Port 1 has 1 to 4 and Port 2 must have 5 to 8. With 1 to 4 on both, Port 2
   repeats Port 1.
3. Use the page Sound and lamps, or fill in the settings above. Keep `brightness_limit` at 30 or less.
4. To look again later, press `T`:

| What you see | What to change |
|---|---|
| Nothing | `controller_ip`, `send_from`, or the universe |
| Other colours than red, green, blue | `colour_order` |
| The walking light is missing at the start of the strip | `first_universe`: some controllers call their first universe 0, others 1 |
| The walking light jumps to another place | the universes or lamps of an output, on the page of the controller |

5. Pull the network cable and write down what the lamps do. Only the controller decides it.

## Test it

    python tools/light_guard_trial.py

It uses the fake controller, presses Blackout 10 times, kills a small test app and
writes a result page. The detailed tests are in `tests/test_light_guard.py`.

    python tools/lamp_test_trial.py

It plays the lamp test for 30 minutes on the fake controller, and checks the colour and
the place of all 1,304 lamps (`--minutes 6` for the shortest).

    python tools/restart_trial.py

It kills the real app 20 times, then Light Guard, plays an effect that never ends, and
stops the app 3 times close together. It takes 55 minutes (`--kills 2` for 9 minutes)
and is silent.

    python tools/flash_trial.py

It counts the flashes of every effect at full brightness on 20 songs, without showing
anything (`--songs 2 --seconds 20` for a short one).

    python tools/patch_trial.py

It plays a person who checks the lamps on simulated strips: all 30 colour orders, several
lengths, wrong values, and the limits during the check (about 1 minute).

    python tools/devices_trial.py

It uses the page Sound and lamps in a real browser, with the real engine, on two chandeliers (about 5 minutes,
silent, needs `playwright`).

    python tools/app_trial.py

It starts every Storage Place from the full app on a simulated NEBULA, compares Preview Output with the
light the controller received, and stops the engine by force twice (about 1 minute, silent).
`--only-keep` tests nothing: it leaves everything open, to try the app by hand.

    python tools/desk_trial.py

It prepares Deck B while Deck A plays, runs five cues, clicks a scene, resumes, and stops the engine by
force twice, on the same simulated NEBULA (about 2 minutes, silent).

    python tools/scene_trial.py

It builds a scene as the page Create does, watches it for one minute on the simulated NEBULA, changes it,
and stops the engine by force (about 2 minutes, silent). It has `--only-keep` too.

    python tools/rehearsal.py

It rehearses the failure evening of the January plan on a simulated MADRIX NEBULA: broken and
stuck effects, no music, network cable, controller off, programs killed or started twice, power
cut (about 12 minutes, silent, no window). `--hours 4` plays a long show with a failure every 8
minutes, and keeps Windows awake.

## Not done yet

- No real controller or strip has been used yet, only the fake controller.
- All outputs have the same colour order.
- The chandelier with its ESP32 does not use Art-Net, so Light Guard does not protect it.

## For developers

- The page: `page.html` and `page.py` (Python's own web server, no other package), `pin.py`.
  Its buttons only set `Light.blackout`, `Light.plain_pressed` and the brightness, as the keys do.
- The app: `app_link.py` asks `connectors/Light_Guard_Link.py` by UDP on `127.0.0.1:9011`, twice per
  second and at each press. The actions go through `core/CommandRouter.py`. A stuck app does not
  answer, and a question older than 1 s is thrown away, never done late.
- The full app: [`docs/contracts/app_contract.md`](../contracts/app_contract.md).
- The page Sound and lamps: `app/pages/devices*.js`, `patch_desk.py` (what it can do), `lamp_patch.py` (what is a good
  patch), `patch_lists.py` (controllers and LEDs: add one there), `search.py`.
- A new patch is used between two pictures, by the thread that sends (`connection.py`). If the
  network refuses it, the old one goes on. Lamps that are left are sent to dark once, because a
  controller keeps what it got. Changes are at least 0.5 s apart: the flash limit cannot see them.
- `--no-patch` ignores the saved patch. The trials use it, so they never reach real lamps.
- The controller: `answers.py` sends an ArtPoll every 2.5 s. No ArtPollReply for 7.5 s means
  "not answering".
- A tap carries the moment of the press, in the computer's clock, so slow Wi-Fi does not move it.

- `light_guard/` never imports the app (checked by a test). The app imports only
  `light_guard/pictures.py`, through `hardware/Light_Guard_Sender.py`, and, for the
  restart, `show_memory.py` and `process_tree.py`, which import nothing else.
- Restart: `light_guard/app_keeper.py` watches, `core/ShowKeeper.py` saves the show and puts
  it back. The app writes in shared memory which effect is drawing, so the name can still be
  read after the app was stuck and killed.
- Exit codes: 2 from Light Guard means "a person must act", and `start_show.bat` stops. 3 from
  the app means "start me again", and is not counted as a stop.
- A picture goes from the app to `127.0.0.1:9010` by UDP, in parts of at most 390 lamps
  (1,188 bytes): `VLG1`, run of the app (uint32), picture number (uint32), part, parts,
  lamps (uint16 each), all little-endian, then R, G, B. A picture with a missing part is
  never shown.
- Order: connected lamps only, picture or plain light or lamp test, brightness and its
  limit, Blackout, flash limit, colour order, universes, Art-Net.

Art-Net™ Designed by and Copyright Artistic Licence Holdings Ltd.
