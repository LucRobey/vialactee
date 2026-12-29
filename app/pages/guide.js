/* Guide: the spirit of the app, how to use it, each page, and every word.
   A name between ** is a button or a title of the app, written as it is there. tests/test_guide.py fails when
   one of them is not in the app any more, or when a "Show me" leads nowhere. */
import {make, parts} from '../make.js';

const SECTIONS = [['spirit', 'The spirit'], ['start', 'Your first ten minutes'], ['fit', 'How it fits together'],
  ['pages', 'Each page'], ['how', 'How do I...'], ['words', 'Glossary']];

const SPIRIT = [
  ['The light follows the music.', 'The app listens to the music and moves the lights with it: the beat, the drums, the bass, the voice, the calm parts and the loud ones. You choose what the lights may do. The app does it at the right moment.'],
  ['You set the limits, the app chooses inside them.', 'A fixed show looks the same every night. A random one can look wrong. Here you say which effects, colors and combinations are allowed, and the app draws a new look from them again and again.'],
  ['One chandelier, one setup.', 'Every chandelier has its own shape. You draw yours once, and all its scenes are made for it. The app is made for bars, clubs and any place with music.'],
  ['You keep control of the stage.', 'No evening starts before you press **▶ Run**. Building a scene that is not on stage never touches the room. If you take the lights by hand, the Cue List pauses and waits for you.'],
  ['You see what you need, the rest is one click away.', 'Each page opens with the everyday controls. Where there is more, **Deep settings** shows it.'],
  ['It says when it is not sure.', 'The app does not hear everything equally well. The Music Analyser gives a trust score to what it hears, and a question mark where it is often wrong.'],
  ['The words come from MADRIX.', 'MADRIX is a known program for LED lights. Where it has a word, we use the same one, so people who know it feel at home. This page explains them all to everyone else.'],
];

const START = [
  ['Play some music.', 'Any music that this computer plays, or that comes in by a cable. The Device Manager then says **Sound heard**.', 'devices', 'Go to the Device Manager'],
  ['Put a scene on stage.', 'In the Scene List, click a scene on the deck marked **Next**, then press **Auto Fade**. It comes in slowly. On a phone, tap a scene: it comes on stage.', 'scenes', 'Go to the Scene List'],
  ['Look at what the app hears.', 'In the Music Analyser, watch the drums, the bass and the voice, and the lights that follow.', 'music', 'Go to the Music Analyser'],
  ['Build your own scene.', 'In the Scene Builder, press **+ Build a new scene**. Start from **Calm** or **Party**, then take out what you do not like. **What it would do** shows the result before anybody else sees it.', 'builder', 'Go to the Scene Builder'],
  ['Prepare an evening.', 'In the Scene List, press **Edit cues**, put your scenes in order, then press **▶ Run**.', 'scenes', 'Go to the Scene List'],
];

const FIT = [['Strips', 'the LEDs of the chandelier'], ['Zones', 'groups of strips'], ['Scene', 'what may play on them'],
  ['Look', 'what plays right now'], ['Deck', 'where it gets ready'], ['Stage', 'what people see']];

const PAGES = [
  ['chandelier', 'Chandelier', 'Draw the real chandelier.', 'First its strips, with their place, their length and their wire. Then its zones, such as Top or Standing. You do this once, when the chandelier is installed or changed.'],
  ['scenes', 'Scene List', 'Run the evening.', 'Two decks: one on stage, and one that prepares what comes next. Between them, the fade, the Cue List and the tempo. This is the page to keep open during the night.'],
  ['live', 'Live', 'Play the light by hand.', 'Choose where, then an effect or colors: the lamps change at once and stay so. The Cue List waits until you press **Back to the show**.'],
  ['builder', 'Scene Builder', 'Make the scenes.', 'Four parts: **Scenes**, **Combinations**, **Effects** and **Colors**. A scene picks from the three others. A scene that is not on stage never reaches the room.'],
  ['music', 'Music Analyser', 'See what the app hears.', 'Voice, melody, bass and drums move across the page, and a heart beats with them. Come here when the lights miss the beat.'],
  ['devices', 'Device Manager', 'Sound in, light out.', 'Choose where the music comes from, and which controller and LEDs receive the light. It says if music arrives and if the controller answers. **Check the lamps** corrects the colors and the number of LEDs with your help.'],
];

const HOW = [
  ['Make a scene that changes by itself', 'In the Scene Builder, press **+ Build a new scene**. Choose the zones, the effects it may use, the combinations and the colors, then press **Save**. For each zone, keep **The algorithm chooses**, always the same effect, or **Off: no light**. **What it would do** shows what comes out of it.'],
  ['Keep one zone still while the others change', 'In the scene, choose an effect for that zone in **Zones and locks**. The algorithm goes on choosing for the others.'],
  ['Make effects play well together', 'Open **Combinations** in the Scene Builder. A saved look puts one effect on each zone. Rules say which effects go together, and which never meet. Then pick the combination in a scene. A change reaches every scene that uses it.'],
  ['Get another look', 'Press **New look**. The algorithm draws again, inside the limits of the scene. On the deck marked **Next**, no lamp changes.'],
  ['Keep the look I see now', 'In the Scene Builder, open a scene and press **Save this look as a combination**. Your scenes can then pick it.'],
  ['Prepare a whole evening', 'In the Scene List, press **Edit cues**, then **+ New list** and **+ Add a cue**. A cue with a duration moves on by itself. A cue without one waits for **Go ▶**. If the scene of a cue was deleted, the cue is skipped. After the end, **▶ Run** starts again from the first cue. The list goes on when you close the page.'],
  ['Change something by hand during the evening', 'Bring another scene on stage, as on any night. The Cue List pauses, and the bottom line says at which cue. **▶ Resume** brings that cue back.'],
  ['Put an effect on by hand', 'On the Live page, choose **Everything**, a zone, or press a strip in the picture. Then choose an effect. It stays until you press **Back to the show**, or bring a scene on stage. **Hold this look** keeps what plays now.'],
  ['Stop the light at once', 'Press **Blackout** in the bottom line. The line turns red and says why the lights are off. Press it again to bring them back. On the simple phone page, **Plain light** also ends it, with a steady light. The clock of the Cue List waits meanwhile.'],
  ['Choose where the sound comes from', 'In the Device Manager, under **Where the music comes from**: what this computer plays, or a cable. When the input changes, the show goes on.'],
  ['Connect an LED controller', 'In the Device Manager, press **Search for controllers** and choose yours, then the type of your LEDs. Press **Check the lamps, then save** and say what you see. **Deep settings** shows what to choose on the page of the controller itself.'],
  ['Correct the beat', 'Press **Tap** in time with the music, 4 times or more. **Automatic tempo** gives the tempo back to the app.'],
  ['Set up a new chandelier', 'On the Chandelier page, press **Another chandelier...** and give the new one a name. Press **+ Add a strip** for each strip, and place it. **Show it on the lamps** lights one strip alone, to check it. Then open **2. Zones**: the app suggests some from the positions. The controller and the kind of LEDs are chosen in **Choose the controller**.'],
  ['Use the app on a phone', 'Take the same Wi-Fi as the computer of the show. Its Light Guard window gives the address and the PIN. Several screens can be open at once, and all of them show the same evening.'],
  ['Know if my work is kept', 'It is kept on the computer of the show when you press **Save**. Every screen then sees it. The copy of before stays beside it, in case the file is damaged.'],
  ['Understand a message at the top', 'If the engine stops, Light Guard starts it again, and the same scene comes back in a few seconds. If it stops too often, press **Start the show again**. Master and **Blackout** go on working. If the lamps do not answer, look at the cable and the power of the controller.'],
];

/* word, meaning, where to see it, "deep" when it is in the deep settings */
const WORDS = [
  ['The chandelier', [
    ['Setup', 'Everything about one chandelier: its strips, its zones, its scenes and its Cue Lists.', 'chandelier'],
    ['Strip', 'One line of LEDs. MADRIX calls everything that lights a fixture.', 'chandelier'],
    ['Zone', 'A group of strips with a name, such as Top or Standing. A scene plays on zones. A strip can be in several zones.', 'chandelier'],
    ['The rest', 'In a scene, the strips that its other zones have not taken.', 'builder'],
    ['Controller', 'The box between the computer and the LEDs, such as a MADRIX NEBULA. Each of its outputs feeds some strips.', 'devices'],
    ['Device Manager', 'The page where you choose the sound input, the controller and the LEDs. MADRIX has the same word.', 'devices'],
    ['Universe', 'A group of 512 values sent to a controller, enough for 170 LEDs of three colors.', 'devices', 'deep'],
    ['Simulated lamps', 'A choice without a controller: the app works, and no real lamp receives the light.', 'devices'],
  ]],
  ['The scenes', [
    ['Scene', 'What may play on the chandelier: zones, effects, colors. It has a name, such as Warm-up.', 'builder'],
    ['Automatic', 'A scene that changes its look by itself, inside the limits you gave.', 'builder'],
    ['Fixed', 'A scene where every zone keeps its effect. The light moves, but the effects stay the same.', 'builder'],
    ['Look', 'What a scene shows at one moment: which effect is on which zone, with which colors.', 'scenes'],
    ['Effect', 'One way for the light to move, such as Rainbow or Power Bar.', 'builder/effects'],
    ['Strip effect', 'An effect that plays on each strip separately.', 'builder/effects'],
    ['Room effect', 'An effect that draws one picture over the whole chandelier.', 'builder/effects'],
    ['Combination', 'What goes well together: a saved look, or a set of rules. Scenes pick from the combinations.', 'builder/combinations'],
    ['Saved look', 'A combination that puts one chosen effect on each zone.', 'builder/combinations'],
    ['Rules', 'A combination that says which effects go together, and which never do.', 'builder/combinations'],
    ['Locked', 'A zone that keeps one effect while the algorithm chooses for the others.', 'builder'],
    ['Algorithm', 'The part of the app that draws each new look. It uses chance, inside your limits.', 'builder'],
    ['Color list', 'Four colors that go together, with a name. In a scene with a color list, the effects with their own colors stay out.', 'builder/colors'],
    ['Transition', 'How one look becomes the next one.', 'builder', 'deep'],
  ]],
  ['During the evening', [
    ['On stage', 'What people see in the room now.', 'scenes'],
    ['Deck A, Deck B', 'Two places for a scene. One is on stage. The other prepares the next scene, out of sight.', 'scenes'],
    ['Next', 'The deck that is not on stage.', 'scenes'],
    ['Preview Output', 'The light that is really sent to the lamps, drawn on the shape of the chandelier.', 'scenes'],
    ['Crossfader', 'The slider between the two decks. Moved by hand, it mixes them.', 'scenes'],
    ['Auto Fade', 'Brings the other deck on stage, in the time you chose.', 'scenes'],
    ['Fade', 'How one deck becomes the other: smooth, another soft one, a sharp one, or Cut, which is at once.', 'scenes'],
    ['Cue', 'One step of an evening: a scene, how it comes in, and how long it stays.', 'scenes'],
    ['Cue List', 'The steps of an evening, in order.', 'scenes'],
    ['Run', 'Starts the Cue List. Nothing moves on before.', 'scenes'],
    ['Go', 'Moves to the next cue now.', 'scenes'],
    ['By hand', 'You hold the light on the Live page. Nothing changes by itself until you go back to the show.', 'live'],
    ['Resume', 'Goes back to the Cue List after you took the lights by hand.', 'scenes'],
    ['Master', 'The brightness of everything. It is in the bottom line of every page, and never passes the limit of the installation.', 'scenes'],
    ['Blackout', 'All lights off at once.', 'scenes'],
    ['Plain light', 'A steady light without the music. The app shows it while the engine starts. It is also a button of the simple phone page.', 'scenes'],
    ['Engine', 'The part of the app that hears the music and draws the light.', 'scenes'],
    ['Light Guard', 'The small program that sends the light to the lamps and watches the engine. It limits the brightness and the flashes.', 'scenes'],
    ['Storage Place', 'MADRIX\'s word for the place where a scene is kept. The simple phone page uses it.', 'scenes'],
  ]],
  ['The music', [
    ['Beat', 'The pulse you clap with.', 'music'],
    ['Bar', 'A group of beats, most often four. Beat 1 is the strong one.', 'music'],
    ['BPM', 'Beats per minute, the speed of the music.', 'music'],
    ['Tap', 'Press it in time with the music to give the app the tempo.', 'music'],
    ['Groove', 'The normal part of a song: the drums go on.', 'music'],
    ['Breakdown', 'The drums stop for a while, and the song gets calm.', 'music'],
    ['Build-up', 'The tension rises before the strong part. The app is often wrong about it.', 'music'],
    ['Drop', 'The moment when everything comes back at full power. The app does not recognize it well yet.', 'music'],
    ['Trust', 'How often the app is right about something it hears, out of 100, measured on known songs.', 'music', 'deep'],
  ]],
];

/** The text, with the names between ** in bold. */
const rich = text => text.split('**').map((piece, i) => i % 2 ? make('b', {textContent: piece}) : piece);
const line = (text, className = '') => make('p', {className}, ...rich(text));
const link = (page, text, className = '') =>
  make('button', {textContent: text, className, onclick: () => { location.hash = page }});

const TEXT = {
  spirit: () => [make('div', {className: 'g2'}, ...SPIRIT.map(([title, text]) =>
    make('div', {}, make('h3', {textContent: title}), line(text))))],
  start: () => [make('ol', {className: 'go'}, ...START.map(([title, text, page, go]) =>
    make('li', {}, make('div', {}, make('h3', {textContent: title}), line(text)), link(page, go))))],
  fit: () => [make('ol', {className: 'ff'}, ...FIT.map(([title, text]) =>
    make('li', {}, make('b', {textContent: title}), make('span', {textContent: text})))),
  line('Strips are grouped in zones. A scene says which effects and colors may play on those zones. From these, the algorithm draws a look, and draws another one later. The scene waits on a deck, then a fade brings it on stage. The music moves the light.')],
  pages: () => [...PAGES.map(([page, title, short, text]) => make('div', {className: 'gp'},
    make('div', {}, make('h3', {textContent: title}), line(`${short} ${text}`)), link(page, `Open ${title}`))),
  line('The bottom line is the same on every page: what is on stage, Run, Master and Blackout.')],
  how: () => HOW.map(([title, text]) => make('details', {}, make('summary', {textContent: title}), line(text))),
  words: () => glossary(),
};

function glossary() {
  const search = make('input', {type: 'search', id: 'gq', placeholder: 'Search a word', ariaLabel: 'Search a word'});
  const none = line('No word matches. Try a shorter one.', 'dim');
  none.hidden = true;
  const groups = WORDS.map(([title, words]) => make('div', {className: 'gg'}, make('h3', {textContent: title}),
    make('dl', {}, ...words.map(([word, meaning, page, deep]) => make('div', {className: 'gw', data: {word: `${word} ${meaning}`.toLowerCase()}},
      make('dt', {textContent: word}, ...(deep ? [make('small', {textContent: 'deep settings'})] : [])),
      make('dd', {textContent: meaning}),
      make('button', {className: 'mini', textContent: 'Show me', ariaLabel: `Show me: ${word}`, onclick: () => { location.hash = page }}))))));
  search.oninput = () => {
    const wanted = search.value.trim().toLowerCase();
    let found = 0;
    for (const group of groups) {
      let here = 0;
      for (const row of group.querySelectorAll('.gw')) { row.hidden = !row.dataset.word.includes(wanted); here += !row.hidden }
      group.hidden = !here;
      found += here;
    }
    none.hidden = found > 0;
  };
  return [search, none, ...groups];
}

export function open(box) {
  box.innerHTML = `<div class="gd"><nav class="gi" aria-label="On this page" data-id="index"></nav><div class="gm" data-id="text">
    <section class="gs pn"><h1>Vialactée moves the lights with the music.</h1><p class="big_">You decide what the chandelier may do. The app listens, and plays it at the right moment. This page explains why it works this way, how to use it, and every word you will meet.</p></section></div></div>`;
  const at = parts(box);
  for (const [key, title] of SECTIONS) {
    const section = make('section', {className: 'gs pn'}, make('h2', {textContent: title}), ...TEXT[key]());
    at.text.append(section);
    at.index.append(make('button', {textContent: title, onclick: () => section.scrollIntoView({block: 'start'})}));
  }
}
