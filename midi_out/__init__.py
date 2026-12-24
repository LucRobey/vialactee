"""MIDI out: a small program of its own that tells a lighting console when the beat is. docs/manuals/midi.md

It imports nothing from the app, and it is the only one to touch the MIDI port. When the app dies its orders stop, and
this program ends the note that is playing before it leaves.
"""
