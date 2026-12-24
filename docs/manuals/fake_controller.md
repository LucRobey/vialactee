# Fake controller

A program that plays the role of an Art-Net LED controller. It shows the lamps
on screen, refuses wrong messages and counts flashes. It needs Python and NumPy.

It is the independent checker of our own light output, so it is written only
from the [official Art-Net 4 specification](https://art-net.org.uk/downloads/art-net.pdf).
Whoever changes it should not copy from, or look at, the program that sends.

## Use it

    python tools/fake_controller

The page opens at http://127.0.0.1:8017. Send Art-Net to `127.0.0.2`, port 6454.

| Option | Meaning |
|---|---|
| `--universes 1-4,8` | the universes it owns (1 to 4 if not given) |
| `--channels 4` | RGBW lamps instead of RGB |
| `--listen 0.0.0.0` | also receive from other computers |
| `--max-rate 60` | pictures per second it accepts without a remark (44) |
| `--record file.csv` | write every accepted picture to a file |

Other programs can read all the counts at http://127.0.0.1:8017/state, and put
them back to zero with a POST to `/start-again`.

## Test it

    python tools/fake_controller/practice.py

This plays correct messages, 10 wrong ones and pictures that flash 2, 3 and 5
times per second. The lamps on the page really flash, so do not run it in front of
someone sensitive to flashing light. The detailed tests are in `tests/test_fake_controller.py`.

To compare with Wireshark, capture UDP port 6454 on the loopback interface while
`practice.py --record record.csv` runs, then:

    python tools/fake_controller/compare_with_wireshark.py capture.pcapng record.csv

## What it decides

- **Refused:** the message breaks the specification, is late, is for another
  universe, or comes from a second sender. The lamps do not change.
- **Remark:** accepted, but bad practice: silent for more than 1 second, ArtSync
  before every universe was sent, lost messages, more than 3 flashes, and so on.
- **Flash:** a change of at least 10% of full brightness and back, with the
  darker side below 80% (WCAG 2). Each colour is watched on its own, which is
  stricter than WCAG: a blue strobe counts too. The large number is what at
  least a quarter of the lamps reached in one second; "busiest lamp" is the
  worst single lamp.

## Differences from a real controller

- Two senders on one universe: a real one mixes them, this one refuses the second.
- A real controller may ignore some mistakes that are refused here.
- It does not answer remote set-up, RDM or firmware messages.
- It does not replace the test with real lamps.
