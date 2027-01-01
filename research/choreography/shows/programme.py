"""What to film: every lab mode and show of the "who is playing" family, on a passage that shows its idea."""
from __future__ import annotations

from typing import NamedTuple, Optional, Tuple


class Item(NamedTuple):
    group: str
    code: str                       # class name in candidates/ or in shows/
    title: str
    rule: str                       # what someone in the room would say
    look: str                       # what to look for on this passage
    song: str                       # track id, or "ending" / "evening" for a made-up sequence
    spans: Tuple[Tuple[float, float], ...]
    against: Optional[str] = None   # the mode of the installation, drawn on the left


ROOM, LOCAL, UPGRADE, PASSAGE, IDEA = "Room effects", "Local modes", "Upgrades of today's modes", "Transitions", "Ideas for the whole show"

PROGRAMME = (
    Item(ROOM, "The_band_mode", "The Band", "Each part of the chandelier is a musician, and it goes dark when that musician stops.",
         "Violet inner pillars: bass. Red outer pillars: drums. Green bridges: guitars and keys. Gold canopy: the singer, who comes in after 7 seconds.", "09", ((8, 32),)),
    Item(ROOM, "Chord_shapes_mode", "Chord Shapes", "Every chord has its own shape and colour, and when the song loops, the shapes loop.",
         "The song turns on a few chords, so the same few shapes keep coming back.", "08", ((40, 64),)),
    Item(ROOM, "The_bounce_mode", "The Bounce", "Boum, the light is on the floor. Tchak, it is on the ceiling.",
         "Cyan on the kick, pink on the snare.", "14", ((60, 80),)),
    Item(ROOM, "Spotlight_mode", "Spotlight", "When someone sings, everything steps back and one place lights up.",
         "The gold arch is the singer. In the gaps the band takes the room back.", "09", ((34, 58),)),
    Item(ROOM, "The_tide_mode", "The Tide", "The room is full of light like water; it drains when the drums leave and floods back when they return.",
         "The water is already sinking; the flood comes 18 seconds in.", "10", ((60, 84),)),
    Item(ROOM, "Daylight_mode", "Daylight", "The brighter the sound, the higher the sun climbs.",
         "Slow on purpose: a red glow low down, then a golden sun as the sound opens up.", "01", ((36, 60),)),

    Item(LOCAL, "Layer_cake_mode", "Layer Cake", "Each musician has a colour; when one plays louder, its slice gets thicker.",
         "From the bottom: bass, instruments, voice, drums.", "09", ((40, 62),)),
    Item(LOCAL, "Rally_mode", "Rally", "The kick throws the ball up, the snare smashes it back.",
         "Up on the kick, down on the snare. When a second kick comes first, the ball hops at the top.", "14", ((60, 80),)),
    Item(LOCAL, "Groove_loop_mode", "Groove Loop", "The strip is one bar of the drums, and a light reads it round and round.",
         "The white dot is the reader. The pattern it leaves behind is the drum pattern of the song.", "08", ((106, 128),)),
    Item(LOCAL, "Chord_road_mode", "Chord Road", "Each chord has its colour, and the chords of the song go by like a road.",
         "The song turns on a few chords, so the same few colours keep coming round.", "08", ((70, 94),)),
    Item(LOCAL, "Singers_lantern_mode", "Singer's Lantern", "The louder someone sings, the wider the light opens.",
         "Watch it close down to an ember when the singer breathes.", "09", ((40, 62),)),
    Item(LOCAL, "Slingshot_mode", "Slingshot", "The light is pulled back while the kick is away, and the kick lets it go.",
         "A shot at 2 seconds, a long wait, a big shot at 16 seconds, then the small regular ones.", "19", ((86, 110),)),

    Item(UPGRADE, "Metronome_bar_mode", "Metronome: the first beat of the bar", "The bright tick falls on beat 1 only.",
         "Today every other beat is bright. New: one in four.", "14", ((100, 114),), "Metronome_mode"),
    Item(UPGRADE, "Middle_bar_snare_mode", "Middle Bar: snare caps", "The kick stretches the bar, the snare lights its two ends.",
         "Look at the white ends of each bar.", "08", ((106, 120),), "Middle_bar_mode"),
    Item(UPGRADE, "Hyper_strobe_drums_mode", "Hyper Strobe: one colour per drum", "The kick flashes in one colour, the snare in another.",
         "Strong flashes, at most one every 0.4 seconds.", "19", ((112, 126),), "Hyper_strobe_mode"),
    Item(UPGRADE, "Shining_stars_layers_mode", "Shining Stars: one star per musician", "The more musicians play, the more stars.",
         "It is also calmer than today's version, which goes over the flash limit.", "06", ((112, 128),), "Shining_stars_mode"),
    Item(UPGRADE, "Bary_rainbow_bright_mode", "Bary Rainbow: centre follows brightness", "The colour at the centre follows how bright the sound is.",
         "Smoother than today's version.", "06", ((112, 128),), "Bary_rainbow_mode"),

    Item(PASSAGE, "The_floor_comes_back", "The Floor Comes Back", "The light loses its ground when the kick leaves, and the new picture lands when it returns.",
         "The pillars empty upward, the canopy waits alone, then the new picture lands 22 seconds in.", "10", ((56, 84),)),
    Item(PASSAGE, "The_voice_walks_in", "The Voice Walks In", "The singer's first note opens one pillar, and the room follows on the next bar.",
         "The second pillar from the left opens at 7 seconds, on the voice; the rest follows from there.", "01", ((40, 60),)),
    Item(PASSAGE, "The_last_lamp", "The Last Lamp", "The song dies, one light stays on, and the next song grows out of it.",
         "The end of Sweet Child O' Mine, a silence, then Pumped Up Kicks.", "ending", ((44, 76),)),
    Item(PASSAGE, "One_strip_per_bar", "One Strip per Bar", "You realise that everything has changed and cannot say when.",
         "Each bar one strip leaves the coloured slices for the bouncing ball.", "08", ((97, 121),)),
    Item(PASSAGE, "Change_one_thing", "Change One Thing", "A change keeps two things and moves the third.",
         "First the place changes, then the colour, then the movement.", "19", ((118, 144),)),

    Item(IDEA, "Same_chorus_same_picture", "Same Chorus, Same Picture", "The light seems to know the song.",
         "Two passages one after the other: 1:22, then one minute later in the song. The pictures of the first come back, on more strips.", "01", ((82, 98), (143.6, 160))),
    Item(IDEA, "The_promise", "The Promise", "The longer the kick is gone, the closer the two halves of the thread. Only the kick makes them touch.",
         "The gold thread starts on the canopy when the kick has left, and closes 18 seconds in, when it returns.", "19", ((287, 309),)),
    Item(IDEA, "Home_and_away", "Home and Away", "The colours feel settled, then foreign, then home again.",
         "Orange comes in at the ends of the strips when a chord is from outside the song's family.", "02", ((60, 86),)),
    Item(IDEA, "The_held_chord", "The Held Chord", "The harmony stops and so does the light. Then it moves.",
         "One chord has lasted more than a minute. It moves 13 seconds in.", "19", ((74, 96),)),
    Item(IDEA, "Earned_light", "Earned Light", "The full chandelier happens once per song.",
         "The first kicks open two more pillars. Then a jump to the return of the kick, 18 seconds in, where the whole room opens.", "10", ((13, 25), (72, 90))),
    Item(IDEA, "Everyone_has_a_seat", "Everyone Has a Seat", "You know where the singer is, whatever the mode.",
         "Three modes one after the other. The second pillar always follows the voice, the outer ones the drums.", "08", ((98, 124),)),
    Item(IDEA, "The_diary", "The Diary", "Between songs, the canopy shows the evening so far.",
         "The ends of three songs, cut together: one more mark each time, at the left of the canopy.", "evening", ((80, 90.5), (110, 120.5), (135, 145))),
    Item(IDEA, "The_round", "The Round", "The pillars sing in canon: each repeats what its neighbour just did.",
         "Together on the big shot, then they drift apart again.", "19", ((96, 118),)),
)
