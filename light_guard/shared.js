/* What the simple page and the Patch page have in common. */
const $ = id => document.getElementById(id);
const WAIT = 2500;
let sayTimer;

async function send(path, body, wait = WAIT) {
  const stop = new AbortController(), timer = setTimeout(() => stop.abort(), wait);
  try {
    const answer = await fetch(path, body === undefined ? {signal: stop.signal} : {
      method: 'POST', signal: stop.signal,
      headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
    return {code: answer.status, value: await answer.json()};
  } finally { clearTimeout(timer) }
}

function say(text) {
  $('say').textContent = text;
  $('say').hidden = !text;
  clearTimeout(sayTimer);
  sayTimer = setTimeout(() => $('say').hidden = true, 5000);
}
