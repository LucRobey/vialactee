"""Checks that Wireshark reads the same values as the fake controller.

    python compare_with_wireshark.py capture.pcapng record.csv

capture.pcapng: what Wireshark (or tshark) captured on UDP port 6454.
record.csv: what the fake controller wrote with --record.
Every picture accepted by the controller must be in the capture, in the same
order, with the same universe, sequence number, length and values.
"""
import csv
import shutil
import subprocess
import sys

FIELDS = ("artnet.output.universe", "artnet.output.sequence",
          "artnet.output.length", "dmx_chan.data_filter")
WINDOWS_TSHARK = r"C:\Program Files\Wireshark\tshark.exe"


def read_capture(path):
    command = [shutil.which("tshark") or WINDOWS_TSHARK, "-r", path,
               "-Y", "artnet.output", "-T", "fields"]
    for field in FIELDS:
        command += ["-e", field]
    lines = subprocess.run(command, capture_output=True, text=True,
                           check=True).stdout.splitlines()
    return [tuple(line.replace(":", "").split("\t")) for line in lines]


def read_record(path):
    with open(path, newline="") as file:
        return [(row["universe"], row["sequence"], row["length"], row["values"])
                for row in csv.DictReader(file)]


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    captured, accepted = read_capture(sys.argv[1]), read_record(sys.argv[2])
    position = 0
    not_accepted = []
    for number, picture in enumerate(accepted, start=1):
        while position < len(captured) and captured[position] != picture:
            not_accepted.append(captured[position])
            position += 1
        if position == len(captured):
            sys.exit(f"DIFFERENT: accepted picture {number} (universe "
                     f"{picture[0]}, sequence {picture[1]}) is not in the capture")
        position += 1
    not_accepted += captured[position:]
    print(f"SAME: {len(accepted)} accepted pictures, all read the same by Wireshark.")
    print(f"{len(not_accepted)} captured ArtDmx messages were not accepted.")
    sys.exit(0 if accepted else 1)


if __name__ == "__main__":
    main()
