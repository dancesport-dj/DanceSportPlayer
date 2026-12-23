"""📱 The one page the phone remote serves: inline, nothing loaded from outside.

The words on it come from the app (`labels`, already translated), so the
phone speaks the desk's language; the defaults below are the English ones.
Everything the server sends back is put on the page as text, never as markup.
"""
import json
import re

from shared.appearance.iconset import SVG

DEFAULT_LABELS = {
    "title": "DanceSport Player remote",
    "pin": "PIN",
    "enter": "Connect",
    "wrong": "Wrong PIN",
    "locked": "Too many wrong PINs — wait, or ask the desk for a new PIN",
    "offline": "No connection to the desk",
    "next": "Next",
    "jump": "Play \"%s\" now? The playing title fades out.",
    "nothing": "Nothing is playing",
    "fade": "Fade out",
    "hold": "Fade & hold",
    "announce": "Announce next dance",
    "xfade": "Crossfade",
    # The deck's own switch says "Auto" in every language, so does this one.
    "auto": "Auto",
    "manual": "Manual",
    "pads": "Cartwall",
    "stop_pads": "Stop all pads",
    "volume": "Volume",
    # The names a screen reader says for the three picture buttons.
    "prev": "Previous title",
    "play_pause": "Play / pause",
    "next_title": "Next title",
    "seek": "Position in the title",
}

PAGE = """<!doctype html>
<html lang="__LANG__"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex">
<title>__TITLE__</title>
<style>
:root { color-scheme: dark; --bg:#12161d; --card:#1d2430; --ink:#eef3fb; --dim:#8a97ab;
        --accent:#5aa0ff; --warn:#ff9800; --bad:#e05555; }
* { box-sizing:border-box; -webkit-tap-highlight-color:transparent; }
body { margin:0; background:var(--bg); color:var(--ink);
       font:16px/1.35 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif; }
main { max-width:560px; margin:0 auto; padding:16px; }
.card { background:var(--card); border-radius:14px; padding:14px 16px; margin-bottom:12px; }
#dance { color:var(--accent); font-weight:600; font-size:15px; min-height:1.2em; }
#song { font-size:22px; font-weight:700; margin:2px 0 8px; overflow-wrap:anywhere; }
.times { display:flex; justify-content:space-between; color:var(--dim);
         font-variant-numeric:tabular-nums; }
.times.ending #left { color:var(--bad); font-weight:700; }
#seek { position:relative; padding:14px 0; margin:-6px 0 -14px; touch-action:none;
        cursor:pointer; user-select:none; -webkit-user-select:none; }
.bar { height:8px; background:#2c3646; border-radius:4px; overflow:hidden; }
.bar > div { height:100%; width:0; background:var(--accent); }
#knob { position:absolute; top:50%; left:0; width:18px; height:18px; margin:-9px 0 0 -9px;
        border-radius:50%; background:var(--ink); pointer-events:none; }
#seek.drag #knob { width:26px; height:26px; margin:-13px 0 0 -13px; }
#seek:focus-visible { outline:2px solid var(--accent); outline-offset:2px; border-radius:6px; }
h2 { font-size:13px; text-transform:uppercase; letter-spacing:.06em; color:var(--dim);
     margin:0 0 6px; font-weight:600; }
#next div { padding:3px 0; overflow-wrap:anywhere; }
#next span { color:var(--accent); margin-right:6px; }
#next div.pick { cursor:pointer; border-radius:8px; padding:6px 4px; margin:0 -4px; }
#next div.pick:active { background:#2a3444; }
.row { display:grid; gap:10px; margin-bottom:12px; }
.row.t { grid-template-columns:1fr 1.4fr 1fr; }
.row.f { grid-template-columns:1fr 1fr; }
.row.s { grid-auto-flow:column; grid-auto-columns:1fr; }
button { font:inherit; color:var(--ink); background:#2a3444; border:0; border-radius:14px;
         min-height:64px; font-size:26px; touch-action:manipulation; }
button:active { filter:brightness(1.4); }
button.small { font-size:16px; min-height:52px; }
button.warn { background:#5a3a12; }
button { display:flex; align-items:center; justify-content:center; gap:.4em; }
button svg { width:1.35em; height:1.35em; flex:none; }
button > span { display:flex; align-items:center; }
.fade { color:#d8a0a0; } .panic { color:#e58080; }
button.on { background:#1f4f8a; outline:2px solid var(--accent); }
#pads { display:grid; grid-template-columns:repeat(auto-fill,minmax(96px,1fr)); gap:8px; }
#pads button { font-size:14px; min-height:58px; padding:6px; overflow-wrap:anywhere; }
#pads button.live { outline:3px solid var(--warn); }
#vol { width:100%; height:36px; accent-color:var(--accent); margin:0; }
#login { text-align:center; }
#login button { display:inline-flex; }   /* a flex box ignores text-align */
#login input { font:inherit; font-size:28px; text-align:center; letter-spacing:.3em;
               /* 8 digits, each with its letter spacing, the padding and the caret */
               width:calc(10ch + 8 * .3em); max-width:100%; box-sizing:border-box;
               padding:8px; border-radius:10px; border:1px solid #3a475b; background:#0e1218;
               color:var(--ink); margin:10px 0; }
#msg { color:var(--warn); min-height:1.3em; text-align:center; }
.hidden { display:none !important; }
</style></head>
<body><main>
<section id="login" class="card hidden">
  <h2 id="l_pin"></h2>
  <input id="pin" inputmode="numeric" autocomplete="off" maxlength="8" aria-labelledby="l_pin">
  <div><button id="go" class="small"></button></div>
</section>
<div id="desk" class="hidden">
  <section class="card">
    <div id="dance"></div><div id="song"></div>
    <div class="times" id="times"><span id="played"></span><span id="left"></span></div>
    <div id="seek" role="slider" tabindex="0" aria-valuemin="0" aria-valuemax="100"
      aria-valuenow="0"><div class="bar"><div id="fill"></div></div><div id="knob"></div></div>
  </section>
  <div class="row t">
    <button data-cmd="prev">__I_prev__</button>
    <button data-cmd="toggle"><span id="i_play">__I_play_circle__</span><span
      id="i_pause" class="hidden">__I_pause_circle__</span></button>
    <button data-cmd="next">__I_next__</button>
  </div>
  <div class="row f">
    <button data-cmd="fade" class="small"><span class="fade">__I_fade_out__</span><span
      id="b_fade"></span></button>
    <button data-cmd="hold" class="small warn"><span class="panic">__I_panic__</span><span
      id="b_hold"></span></button>
  </div>
  <section class="card"><h2><span id="l_volume"></span> <span id="v_pct"></span></h2>
    <input id="vol" type="range" min="0" max="100" step="1" value="0"
      aria-labelledby="l_volume"></section>
  <div class="row"><button data-cmd="announce" class="small" id="b_announce"
    aria-pressed="false">__I_speak__<span id="l_announce"></span></button></div>
  <div class="row s"><button data-cmd="advance" class="small" id="b_advance"
    aria-pressed="false"><span id="i_auto">__I_next__</span><span id="i_manual"
    class="hidden">__I_hand__</span><span id="l_advance"></span></button>
    <button data-cmd="xfade" class="small hidden" id="b_xfade"
      aria-pressed="false">__I_shuffle__<span id="l_xfade"></span></button></div>
  <section class="card"><h2 id="l_next"></h2><div id="next"></div></section>
  <section class="card" id="padcard"><h2 id="l_pads"></h2><div id="pads"></div>
    <div style="margin-top:8px"><button data-cmd="stop_pads" class="small"
      style="width:100%">__I_stop__<span id="b_stop"></span></button></div></section>
</div>
<div id="msg" role="status" aria-live="polite"></div>
</main>
<script>
"use strict";
const L = __LABELS__;
const $ = (id) => document.getElementById(id);
let pin = "";
try { pin = localStorage.getItem("dp_pin") || ""; } catch (e) {}
function savePin(v) { pin = v; try { v ? localStorage.setItem("dp_pin", v)
                                      : localStorage.removeItem("dp_pin"); } catch (e) {} }
// The desk's QR code carries the PIN after the "#": a browser never sends
// that part, so it reaches this page only. Kept, then wiped from the bar.
const fromQr = /^#pin=([0-9]{1,8})$/.exec(location.hash);
if (fromQr) { savePin(fromQr[1]); history.replaceState(null, "", location.pathname); }
$("l_pin").textContent = L.pin; $("go").textContent = L.enter;
$("l_next").textContent = L.next; $("l_pads").textContent = L.pads;
$("l_volume").textContent = L.volume;
$("b_fade").textContent = L.fade;
$("b_hold").textContent = L.hold;
$("l_announce").textContent = L.announce;
$("l_xfade").textContent = L.xfade;
$("b_stop").textContent = L.stop_pads;
document.querySelector('button[data-cmd="prev"]').setAttribute("aria-label", L.prev);
document.querySelector('button[data-cmd="toggle"]').setAttribute("aria-label", L.play_pause);
document.querySelector('button[data-cmd="next"]').setAttribute("aria-label", L.next_title);
document.title = L.title;
function show(loggedIn, msg) {
  $("login").classList.toggle("hidden", loggedIn);
  $("desk").classList.toggle("hidden", !loggedIn);
  $("msg").textContent = msg || "";
}
function refused(status) {
  if (status === 401) { savePin(""); show(false, L.wrong); return true; }
  if (status === 429) { show(false, L.locked); return true; }
  return false;
}
// A stalled link gives up after this long: a hanging call holds one of the
// few connections the browser has, and the next tap would wait behind it.
const ANSWER_MS = 5000;
// The answer as { status, state, stale }: `stale` when the PIN changed while
// it was on its way, so that its verdict is no longer about this one.
async function call(method, path, body) {
  const asked = pin;
  const cut = new AbortController();
  const timer = setTimeout(() => cut.abort(), ANSWER_MS);
  try {
    const r = await fetch(path, { method, cache: "no-store", signal: cut.signal,
      headers: Object.assign({ "X-Remote-Pin": pin },
                             body ? { "Content-Type": "application/json" } : {}),
      body: body ? JSON.stringify(body) : undefined });
    const state = r.ok && !body ? await r.json() : null;
    return { status: r.status, state, stale: asked !== pin };
  } finally { clearTimeout(timer); }
}
let padsKey = "";
// A drag on the bar: the fill follows the finger, the poll leaves it alone
// until the desk has seeked, and only the release is sent.
let held = null;
// Where the desk is, as the last poll said: the keys step on from there.
let at = 0;
function showBar(f) {
  const pc = (100 * Math.max(0, Math.min(1, f))).toFixed(1) + "%";
  $("fill").style.width = pc; $("knob").style.left = pc;
}
// A pad's label in black or white, whichever reads better on the colour the
// DJ gave it: light ink vanishes on a yellow pad.
function inkOn(hex) {
  let h = hex.slice(1);
  if (h.length <= 4) h = [...h].map((c) => c + c).join("");
  const lin = (i) => {
    const c = parseInt(h.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  const y = 0.2126 * lin(0) + 0.7152 * lin(2) + 0.0722 * lin(4);
  return (y + 0.05) / 0.05 >= 1.05 / (y + 0.05) ? "#0b1424" : "#ffffff";
}
let volDrag = false;
// The level still to be sent, and whether one is on its way: one at a time,
// so that no older level reaches the desk last.
let volWant = null, volBusy = false;
function showVol(f) {
  const pc = Math.round(100 * Math.max(0, Math.min(1, f)));
  $("vol").value = pc; $("v_pct").textContent = pc + "%";
}
function render(s) {
  $("dance").textContent = s.dance || "";
  $("song").textContent = s.title || L.nothing;
  $("played").textContent = s.played || "";
  $("left").textContent = s.left || "";
  $("times").classList.toggle("ending", !!s.ending);
  $("i_play").classList.toggle("hidden", !!s.playing);
  $("i_pause").classList.toggle("hidden", !s.playing);
  $("b_announce").classList.toggle("on", !!s.announce);
  $("b_announce").setAttribute("aria-pressed", s.announce ? "true" : "false");
  const auto = !!s.advance;
  $("b_advance").classList.toggle("on", auto);
  $("b_advance").setAttribute("aria-pressed", auto ? "true" : "false");
  $("i_auto").classList.toggle("hidden", !auto);
  $("i_manual").classList.toggle("hidden", auto);
  $("l_advance").textContent = auto ? L.auto : L.manual;
  // null: titles cannot cross (Manual, or a pause), and the desk hides it too
  const xf = s.xfade;
  $("b_xfade").classList.toggle("hidden", xf === null || xf === undefined);
  $("b_xfade").classList.toggle("on", !!xf);
  $("b_xfade").setAttribute("aria-pressed", xf ? "true" : "false");
  at = s.fraction || 0;
  if (held === null) showBar(at);
  seek.setAttribute("aria-valuenow", String(Math.round(100 * at)));
  if (s.played) seek.setAttribute("aria-valuetext", s.played);
  else seek.removeAttribute("aria-valuetext");
  // Volume: the poll leaves the slider alone while a finger is on it, and
  // until the desk has the last level.
  if (!volDrag && !volBusy && typeof s.volume === "number") showVol(s.volume);
  const nx = $("next"); nx.replaceChildren();
  (s.next || []).forEach(([dance, title], i) => {
    const d = document.createElement("div"), sp = document.createElement("span");
    sp.textContent = dance; d.append(sp, document.createTextNode(title));
    // A tap plays it now, so the phone asks first: a finger scrolling past
    // must not cut the running title off.
    d.className = "pick";
    d.tabIndex = 0; d.setAttribute("role", "button");   // a keyboard reaches it too
    d.addEventListener("click", () => {
      if (confirm(L.jump.replace("%s", () => title))) send({ cmd: "jump", to: i, title });
    });
    d.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); d.click(); }
    });
    nx.append(d);
  });
  const pads = s.pads || [];
  $("padcard").classList.toggle("hidden", pads.length === 0);
  const key = JSON.stringify(pads.map((p) => [p.id, p.label, p.colour]));
  if (key !== padsKey) {
    padsKey = key;
    const box = $("pads"); box.replaceChildren();
    pads.forEach((p) => {
      const b = document.createElement("button");
      b.textContent = p.label;
      if (/^#[0-9a-fA-F]{3,8}$/.test(p.colour || "")) {
        b.style.background = p.colour;
        b.style.color = inkOn(p.colour);
      }
      b.addEventListener("click", () => send({ cmd: "pad", pad: p.id }));
      box.append(b);
    });
  }
  [...$("pads").children].forEach((b, i) => b.classList.toggle("live", !!(pads[i] || {}).live));
}
// Polls run side by side after a tap; one that was asked before the newest
// drawn one says nothing any more.
let polls = 0, drawn = 0, waiting = 0;
async function poll() {
  // The form once up stays as it is: its line may say why it came back.
  if (!pin) { if ($("login").classList.contains("hidden")) show(false); return; }
  const mine = ++polls;
  waiting += 1;
  try {
    const r = await call("GET", "/api/state");
    if (r.stale || mine < drawn) return;
    drawn = mine;
    if (refused(r.status)) return;
    if (r.state) { render(r.state); show(true); }
  } catch (e) { if (mine > drawn) $("msg").textContent = L.offline; }
  finally { waiting -= 1; }
}
// One command to the desk: true when it got there and was not refused.
async function post(body) {
  try {
    const r = await call("POST", "/api/cmd", body);
    return r.stale || !refused(r.status);
  } catch (e) { $("msg").textContent = L.offline; return false; }
}
async function send(body) { if (await post(body)) await poll(); }
document.querySelectorAll("button[data-cmd]").forEach((b) =>
  b.addEventListener("click", () => send({ cmd: b.dataset.cmd })));
const seek = $("seek");
seek.setAttribute("aria-label", L.seek);
function barAt(e) {
  const r = seek.getBoundingClientRect();
  return Math.max(0, Math.min(1, (e.clientX - r.left) / r.width));
}
seek.addEventListener("pointerdown", (e) => {
  seek.setPointerCapture(e.pointerId); seek.classList.add("drag");
  held = barAt(e); showBar(held);
});
seek.addEventListener("pointermove", (e) => {
  if (held !== null && seek.classList.contains("drag")) { held = barAt(e); showBar(held); }
});
seek.addEventListener("pointerup", (e) => {
  if (!seek.classList.contains("drag")) return;
  seek.classList.remove("drag"); held = barAt(e); showBar(held);
  send({ cmd: "seek", to: held }).finally(() => { held = null; });
});
seek.addEventListener("pointercancel", () => { seek.classList.remove("drag"); held = null; });
// Without a finger: the keys (or a screen reader's swipe) step 5 %, Home
// starts over. No End: at a live evening it would cut the title off.
const SEEK_STEP = 0.05;
seek.addEventListener("keydown", (e) => {
  const step = { "ArrowRight": SEEK_STEP, "ArrowUp": SEEK_STEP,
                 "ArrowLeft": -SEEK_STEP, "ArrowDown": -SEEK_STEP }[e.key];
  if (step === undefined && e.key !== "Home") return;
  e.preventDefault();
  const to = e.key === "Home" ? 0 : Math.max(0, Math.min(1, at + step));
  at = to; held = to; showBar(to);
  send({ cmd: "seek", to }).finally(() => { held = null; });
});
// Sent while the thumb moves (at most every 150 ms) and once more on release.
const vol = $("vol");
let volSent = 0;
async function sendVol(final) {
  const now = Date.now();
  if (!final && now - volSent < 150) return;
  volSent = now;
  volWant = Number(vol.value) / 100;
  if (volBusy) return;
  volBusy = true;
  while (volWant !== null) {
    const level = volWant;
    volWant = null;
    if (await post({ cmd: "volume", level }) && volWant === null) await poll();
  }
  volBusy = false;
}
vol.addEventListener("input", () => {
  volDrag = true; $("v_pct").textContent = vol.value + "%"; sendVol(false);
});
vol.addEventListener("change", () => { sendVol(true); volDrag = false; });
$("go").addEventListener("click", () => { savePin($("pin").value.trim()); poll(); });
$("pin").addEventListener("keydown", (e) => { if (e.key === "Enter") $("go").click(); });
poll(); setInterval(() => { if (!waiting) poll(); }, 1000);
</script></body></html>
"""


# The big player card's own artwork (shared/appearance/iconset.py), so the phone's
# buttons look like the desk's — not like whatever emoji the phone draws.
ICON_SLOT = re.compile(r"__I_([a-z_]+?)__")


def _svg(name: str) -> str:
    view_box, body = SVG[name]
    return (f'<svg viewBox="{view_box}" fill="currentColor" aria-hidden="true">'
            f'{body}</svg>')


# The page's language travels with the words, as labels["lang"]: the app's
# own code ("de"), so a screen reader on the phone reads with the right voice.
LANGUAGE_CODE = re.compile(r"[a-z]{2,3}(-[A-Za-z0-9]{2,8})?")


def page_language(labels: dict) -> str:
    """The code for <html lang>: labels["lang"] when it is one, else "en"."""
    lang = labels.get("lang")
    return lang if isinstance(lang, str) and LANGUAGE_CODE.fullmatch(lang) else "en"


def page_words(labels: dict, defaults: dict) -> dict:
    """The page's words: the translated ones over the English defaults."""
    return {**defaults, **{k: str(v) for k, v in labels.items() if k != "lang"}}


def page_html(labels: dict) -> str:
    words = page_words(labels, DEFAULT_LABELS)
    # Inside a <script>: a "</" in a translation must not end it.
    blob = json.dumps(words, ensure_ascii=False).replace("</", "<\\/")
    title = (words["title"].replace("&", "&amp;").replace("<", "&lt;")
             .replace(">", "&gt;"))
    page = ICON_SLOT.sub(lambda m: _svg(m.group(1)), PAGE)
    return (page.replace("__TITLE__", title).replace("__LABELS__", blob)
            .replace("__LANG__", page_language(labels)))
