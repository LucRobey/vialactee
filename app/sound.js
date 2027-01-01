/* What the pages Sound and lamps and What it hears both say about the sound input. */
export const INPUTS = {computer: 'What this computer plays', aux: 'Aux input', usb: 'USB sound input'};
export const inputName = input => INPUTS[input.input] || input.start;

/* The order of the values of a picture in the answer of `music_heard` (core/MusicView.py). */
export const COLUMNS = ['t', 'voice', 'melody', 'bass', 'drums', 'loudness', 'beat', 'bar', 'kick', 'snare', 'hat', 'drop', 'section_change'];

/** Does music really arrive? [good, bad or idle, in short, what to look at]. `heard`: an answer of `music_heard`, or null. */
export function arrival(heard) {
  if (!heard) return ['idle', 'No answer.', 'The engine does not answer. What it hears is not known.'];
  const stream = heard.input?.stream;
  if (stream === 'disconnected') return ['bad', 'Input not found.', 'Plug it in, or choose another one. It is tried again every second.'];
  if (stream === 'starting') return ['idle', 'Opening the input.', ''];
  if (heard.heard) return ['good', 'Sound heard.', ''];
  return ['bad', 'No sound.', heard.input ? 'The input is open, but nothing is playing or the level is too low.' : ''];
}
