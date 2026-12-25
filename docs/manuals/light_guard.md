# Light Guard

A small program, separate from the app, and the only one that sends light to the
lamps by Art-Net. When the app is stuck or stops, Light Guard goes on.

The app gives its pictures to Light Guard, on the same computer. Light Guard sends
the light 40 times per second, by its own clock.

## Use it

Open two windows in the project folder, and start Light Guard first:

    python -m light_guard
    python Main.py --light-guard

The keys work only in the Light Guard window, after a click in it:

| Key | What it does |
|---|---|
| `B` | Blackout: every lamp off at once. Again to come back |
| `P` | Plain light instead of the show. Again to come back |
| `+` `-` | Brightness, by steps of 5%, never above the limit |
| `Ctrl+C` | Stop. The lamps go dark |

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
| Plain light, Blackout | As the keys. They work, with Master, even when the app is stuck |
| Sound heard | The app receives sound, and not only silence |
| Lamps answering | The controller answers on the network. If not, the page says so in less than 10 s. **It cannot see a strip that is unplugged from the controller**: Art-Net does not tell |

When the page cannot know something, it says "unknown".

To change the PIN, delete the file `page_pin.json` in the `config` folder and start Light Guard again. Every phone must
then enter the new one. The page is not encrypted: do not put it on the Wi-Fi of the guests.
The PIN protects this page only: do not turn on `startServer` in `config/app_config.json` in
public, because the old web app has no PIN.

To see the lamps without any hardware, open the [fake controller](fake_controller.md)
in a third window. A full chandelier needs 9 universes:

    python tools/fake_controller --universes 1-9

## What the lamps do

| When | The lamps |
|---|---|
| No app yet | Plain light |
| The app is stuck or stops | Hold the last picture 2 s, then fade to plain light in 3 s |
| The app comes back | Fade to the show in 1 s. If it was away less than 2 s, nothing is seen |
| A second app starts | No change: it is refused while the first one plays |
| A second Light Guard starts | No change: it stops with a message |
| Light Guard itself dies | What the controller is set to do. Light Guard cannot decide it |

## Settings

In `config/light_guard.json`, read when Light Guard starts:

| Setting | Meaning |
|---|---|
| `controller_ip` | address of the controller; `127.0.0.2` is the fake one |
| `send_from` | address of the network card to use, or `auto` |
| `first_universe` | universe of the first lamp. Each strip then starts its own universe |
| `brightness` | brightness at the start, in % |
| `brightness_limit` | the brightness that nobody can pass, in %. **Keep 30 or less with real lamps until the flash limit exists** |
| `page_port` | the last part of the page's address |
| `plain_light` | red, green and blue of the plain light, before brightness |

The number of lamps comes from the description of the chandelier
(`hardware_profile`, or `--profile small`).

Light Guard is the only one that dims: with `--light-guard` the app starts at 100% and
its own `luminosity` setting is not used. Moving the brightness on the app's web page
still dims the picture before Light Guard, but it cannot pass the limit.

## Test it

    python tools/light_guard_trial.py

It uses the fake controller, presses Blackout 10 times, kills a small test app and
writes a result page. The detailed tests are in `tests/test_light_guard.py`.

## Not done yet

- The number of flashes is not limited.
- The app is not started again by itself.
- Each strip must be RGB in that order. There is no ArtSync.
- The chandelier with its ESP32 does not use Art-Net, so Light Guard does not protect it.

## For developers

- The page: `page.html` and `page.py` (Python's own web server, no other package), `pin.py`.
  Its buttons only set `Light.blackout`, `Light.plain_pressed` and the brightness, as the keys do.
- The app: `app_link.py` asks `connectors/Light_Guard_Link.py` by UDP on `127.0.0.1:9011`, twice per
  second and at each press. The actions go through `core/CommandRouter.py`. A stuck app does not
  answer, and a question older than 1 s is thrown away, never done late.
- The controller: `answers.py` sends an ArtPoll every 2.5 s. No ArtPollReply for 7.5 s means
  "not answering".
- A tap carries the moment of the press, in the computer's clock, so slow Wi-Fi does not move it.

- `light_guard/` never imports the app (checked by a test). The app imports only
  `light_guard/pictures.py`, through `hardware/Light_Guard_Sender.py`.
- A picture goes from the app to `127.0.0.1:9010` by UDP, in parts of at most 390 lamps
  (1,188 bytes): `VLG1`, run of the app (uint32), picture number (uint32), part, parts,
  lamps (uint16 each), all little-endian, then R, G, B. A picture with a missing part is
  never shown.
- Order: picture or plain light, brightness and its limit, Blackout, universes, Art-Net.
  The flash limit will go between the brightness and the Blackout.

Art-Net™ Designed by and Copyright Artistic Licence Holdings Ltd.
