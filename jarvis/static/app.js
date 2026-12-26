import { createOverlay } from "./overlay.js";
import { takeSentences } from "./sentences.js";
import * as audio from "./audio.js";

const $ = (id) => document.getElementById(id);
const stage = $("stage"), photo = $("photo"), transcript = $("transcript"), notice = $("notice");
const HEADERS = { "X-Jarvis": "1" };
const MAX_HISTORY = 30;

let state = "idle";
let history = [];
let turn = new AbortController(); // aborting this stops the reply and the voice
let holding = false, starting = null, awake = false, errorTimer, title = "sir";

const setState = (next) => { state = next; stage.dataset.state = next; };

// Keep the stage the same shape as whatever photo is supplied.
const fit = () => {
  stage.style.setProperty("--ratio", `${photo.naturalWidth} / ${photo.naturalHeight}`);
  stage.style.setProperty("--ratio-n", photo.naturalWidth / photo.naturalHeight);
};
photo.complete ? fit() : photo.addEventListener("load", fit);

createOverlay($("fx"), photo, () => state,
  () => state === "listening" ? audio.level("mic") : state === "speaking" ? audio.level("out") : 0);

function showError(message) {
  notice.textContent = message;
  notice.hidden = false;
  setState("error");
  clearTimeout(errorTimer);
  errorTimer = setTimeout(() => { notice.hidden = true; if (state === "error") setState("idle"); }, 7000);
}

function addLine(role, text) {
  const p = document.createElement("p");
  p.className = role;
  p.textContent = text;
  transcript.append(p);
  transcript.scrollTop = transcript.scrollHeight;
  return p;
}

async function api(path, options) {
  let response;
  try {
    response = await fetch(path, options);
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error("Cannot reach the JARVIS server. Is run.py still running?");
  }
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(typeof body.detail === "string" ? body.detail : `Request failed (${response.status}).`);
  }
  return response;
}

const post = (path, body, signal) => api(path, {
  method: "POST", signal, headers: { ...HEADERS, "Content-Type": "application/json" }, body: JSON.stringify(body),
});

function interrupt() {
  turn.abort();
  turn = new AbortController();
  if (state !== "listening") setState("idle");
}

// Speaks sentences in order while fetching them as early as possible.
function speaker(signal) {
  let chain = Promise.resolve(), failed = null;
  return {
    say(text) {
      const audioData = post("/api/tts", { text }, signal).then((r) => r.arrayBuffer());
      audioData.catch(() => {});
      chain = chain.then(async () => {
        if (failed || signal.aborted) return;
        try {
          const data = await audioData;
          if (signal.aborted) return;
          setState("speaking");
          await audio.play(data, signal);
        } catch (error) {
          failed = error;
        }
      });
    },
    async done() {
      await chain;
      if (failed && !signal.aborted) throw failed;
    },
  };
}

async function ask(text) {
  interrupt();
  const { signal } = turn;
  notice.hidden = true;
  addLine("user", text);
  history.push({ role: "user", content: text });
  history = history.slice(-MAX_HISTORY);
  setState("thinking");
  const line = addLine("assistant", "");
  const voice = speaker(signal);
  let reply = "", pending = "";
  try {
    const response = await post("/api/chat", { messages: history }, signal);
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = "", finished = false;
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += value;
      const rows = buffer.split("\n");
      buffer = rows.pop();
      for (const row of rows.filter(Boolean)) {
        const data = JSON.parse(row);
        if (data.error) throw new Error(data.error);
        if (data.done) finished = true;
        if (!data.delta) continue;
        reply += data.delta;
        pending += data.delta;
        line.textContent = reply;
        transcript.scrollTop = transcript.scrollHeight;
        const [ready, rest] = takeSentences(pending);
        pending = rest;
        ready.forEach((s) => voice.say(s.slice(0, 2000)));
      }
    }
    if (!finished) throw new Error("The reply was cut off. Please try again.");
    if (pending.trim()) voice.say(pending.trim().slice(0, 2000));
    await voice.done();
    if (!signal.aborted) setState("idle");
  } catch (error) {
    if (!signal.aborted) showError(error.message);
  } finally {
    // Remember what was actually said, even if interrupted.
    if (reply) history.push({ role: "assistant", content: reply.slice(0, 8000) });
    else line.remove();
  }
}

async function startTalking() {
  if (!awake || holding) return;
  holding = true;
  interrupt();
  notice.hidden = true;
  setState("listening");
  starting = audio.startRecording().then(() => true, (error) => { showError(error.message); return false; });
}

async function stopTalking() {
  if (!holding) return;
  holding = false;
  if (!(await starting)) return;
  const blob = await audio.stopRecording();
  if (holding) return;
  if (!blob || blob.size < 1500) { setState("idle"); return; }
  setState("thinking");
  const { signal } = turn;
  try {
    const response = await api("/api/stt", {
      method: "POST", signal, headers: { ...HEADERS, "Content-Type": blob.type }, body: blob,
    });
    const { text } = await response.json();
    if (signal.aborted) return;
    if (text) await ask(text.slice(0, 2000));
    else showError("I did not catch that. Hold the button while you speak.");
  } catch (error) {
    if (!signal.aborted) showError(error.message);
  }
}

async function wake() {
  $("start").hidden = true;
  await audio.unlockAudio();
  awake = true;
  let status;
  try {
    status = await (await api("/api/status")).json();
  } catch (error) {
    return showError(error.message);
  }
  if (status.missing.length) return showError(`Add ${status.missing.join(", ")} by running setup_keys.py, then restart.`);
  title = status.title;
  const hour = new Date().getHours();
  const part = hour < 12 ? "morning" : hour < 17 ? "afternoon" : "evening";
  const greeting = `Good ${part}, ${title}. All is ready when you are.`;
  addLine("assistant", greeting);
  const { signal } = turn;
  const voice = speaker(signal);
  voice.say(greeting);
  try {
    await voice.done();
    if (!signal.aborted) setState("idle");
  } catch (error) {
    if (!signal.aborted) showError(error.message);
  }
}

$("start").querySelector("button").addEventListener("click", wake);
$("mic").addEventListener("pointerdown", (e) => { e.currentTarget.setPointerCapture(e.pointerId); startTalking(); });
$("mic").addEventListener("pointerup", stopTalking);
$("mic").addEventListener("pointercancel", stopTalking);

const typing = () => ["INPUT", "TEXTAREA"].includes(document.activeElement?.tagName) && $("text").value !== "";
addEventListener("keydown", (e) => {
  if (e.key === "Escape") interrupt();
  if (e.code !== "Space" || !awake || typing()) return;
  e.preventDefault();
  if (!e.repeat) startTalking();
});
addEventListener("keyup", (e) => { if (e.code === "Space" && holding) { e.preventDefault(); stopTalking(); } });
addEventListener("blur", stopTalking);

$("form").addEventListener("submit", (e) => {
  e.preventDefault();
  const text = $("text").value.trim();
  if (!text || !awake) return;
  $("text").value = "";
  ask(text);
});
$("clear").addEventListener("click", () => {
  interrupt();
  history = [];
  // Let the interrupted turn finish its cleanup before wiping.
  setTimeout(() => { history = []; transcript.replaceChildren(); }, 0);
});
