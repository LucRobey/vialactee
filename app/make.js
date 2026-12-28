/** An element, its properties and its content. A text is always shown as a text, never read as HTML. */
export function make(tag, properties = {}, ...content) {
  const {data, ...others} = properties, element = Object.assign(document.createElement(tag), others);
  Object.assign(element.dataset, data);
  element.append(...content);
  return element;
}
/** The elements of a box that have data-id, by that name. */
export const parts = box => Object.fromEntries([...box.querySelectorAll('[data-id]')].map(e => [e.dataset.id, e]));
/** One message at a time, and always the last value: for something that is dragged. */
export function lastValue(send) {
  let sending = false, wanted = null;
  return async value => {
    wanted = value;
    if (sending) return;
    sending = true;
    try { while (wanted !== null) { const next = wanted; wanted = null; await send(next) } }
    finally { sending = false }
  };
}
