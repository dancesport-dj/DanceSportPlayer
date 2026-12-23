"""📨 The page guests open: search the library, request a title, or write a wish
— and, on its second tab, see what plays next.

One page for every way a guest gets here: the desk's own guest server on the
Wi-Fi, or the same server behind a Cloudflare tunnel. Every address on it is
relative (`api/...`): it works under whatever host and path serves it.

The event code travels after the "#" of the address the QR code holds, so the
browser keeps it to itself; the page sends it in a header with every call.
The words come from the app (`labels`, already translated), as on the phone
remote. Everything a server sends back goes onto the page as text, never as
markup.
"""
import json

from shared.remote.remote_page import page_language, page_words

GUEST_CODE_HEADER = "X-Guest-Code"
# 📱 A random ID the page makes once and keeps in the phone's localStorage, so
# guests behind one address (a carrier's shared IP on mobile data) count apart.
GUEST_DEVICE_HEADER = "X-Guest-Device"
DEVICE_ID_HEX = 32
MAX_WISH = 120
MAX_NAME = 30   # the name a guest may give with their requests
# How often the page asks what plays (the desk publishes every 2 s): 20 s made
# guests wait for news (owner, 2026-12-20). Not while the screen is off.
POLL_SECS = 10

# ✕ Why the DJ dismissed a request, as the guest who asked reads it; the
# DJ can also write their own words ("other") or give none.
DROP_REASONS = ("unsuitable", "wrong_dance", "played", "missing")

DEFAULT_LABELS = {
    "title": "Song requests",
    "now": "Now playing",
    "tab_request": "Request a song",
    "tab_next": "Up next",
    "next_empty": "Nothing lined up yet",
    "search": "Search a title or artist",
    "dance": "Dance",
    "all_dances": "All dances",
    "loading": "Loading the titles…",
    "no_hits": "No matching title — write it as a wish below",
    # {n}: how many more titles match.
    "more": "Show more ({n} left)",
    "request": "Request",
    "requested": "Requested",
    "wish": "Not in the list? Write your wish:",
    "send": "Send",
    "sent": "Thank you — the DJ has your request",
    "too_many": "That was a lot of requests — please wait a few minutes",
    "closed": "Requests are closed right now",
    "old_code": "This link is out of date — scan the current QR code",
    "offline": "No connection to the DJ — try again in a moment",
    "cap_reached": "That is all the songs one guest can request tonight",
    # {n}: how many titles one phone may request tonight.
    "cap_phone": "You have requested {n} titles tonight, the most one phone can. "
                 "A wish written below still reaches the DJ.",
    "cap_address": "The phones on this network have used their titles for tonight "
                   "({n} each). A wish written below still reaches the DJ.",
    "already_asked": "You have already asked for this title",
    "mine": "Your requests",
    "name": "Your name (optional) — the DJ sees it with your requests",
    # {n}: how many songs play before it.
    "state_sent": "Sent to the DJ",
    "state_queued": "Coming up in about {n} songs",
    "state_planned": "Already planned — in about {n} songs",
    "state_waiting": "Waiting for a free spot",
    "state_inbox": "With the DJ",
    "state_taken": "On the DJ's wishlist",
    "state_scheduled": "On the DJ's playlist",
    # {n}: how many songs play before it.
    "state_scheduled_in": "On the DJ's playlist — in about {n} songs",
    "state_scheduled_next": "On the DJ's playlist — up next",
    # {m}: about how many minutes until it starts.
    "in_minutes": "≈ {m} min",
    "state_dropped": "Not this time",
    "reason_unsuitable": "Not suitable for this event",
    "reason_wrong_dance": "Wrong dance or tempo for now",
    "reason_played": "Already played tonight",
    "reason_missing": "Not in the library",
    "state_playing": "Playing now",
    "state_played": "Played",
    "take_back": "Take back",
    "taken_back": "Taken back",
    "take_back_late": "Too late — the DJ has placed or answered it already",
}

PAGE = """<!doctype html>
<html lang="__LANG__"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex">
<title>__TITLE__</title>
<style>
:root { color-scheme: dark; --bg:#12161d; --card:#1d2430; --ink:#eef3fb; --dim:#8a97ab;
        --accent:#5aa0ff; --on-accent:#0b1424; --good:#4caf50; --bad:#c62828; }
* { box-sizing:border-box; -webkit-tap-highlight-color:transparent; }
::selection { background:var(--accent); color:var(--on-accent); }
body { margin:0; background:var(--bg); color:var(--ink);
       font:16px/1.35 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif; }
main { max-width:560px; margin:0 auto; padding:16px; }
h1 { font-size:22px; margin:4px 0 12px; }
.card { background:var(--card); border-radius:14px; padding:12px 14px; margin-bottom:12px; }
h2 { font-size:13px; text-transform:uppercase; letter-spacing:.06em; color:var(--dim);
     margin:0 0 4px; font-weight:600; }
#now { overflow-wrap:anywhere; }
#now span { color:var(--accent); margin-right:6px; }
input, select { width:100%; font:inherit; color:var(--ink); background:#11161f; border:1px solid #2c3646;
        border-radius:10px; padding:11px 12px; caret-color:var(--accent); }
input:focus, select:focus { outline:2px solid var(--accent); border-color:transparent; }
#hits { margin-top:8px; }
#more { width:100%; margin-top:8px; background:#2a3446; color:var(--ink); }
.hit { display:flex; align-items:center; gap:10px; padding:8px 0; border-top:1px solid #2a3240; }
.hit:first-child { border-top:none; }
.hit div { flex:1; min-width:0; overflow-wrap:anywhere; color:var(--ink); }
.hit small { display:block; color:var(--dim); }
.hit .d { color:var(--accent); }
.i { width:1.15em; height:1.15em; flex:none; vertical-align:-0.2em; }
#nowh { display:flex; align-items:center; gap:6px; }
#nowh .i { color:var(--accent); }
.selwrap { position:relative; margin-bottom:8px; }
.selwrap select { appearance:none; -webkit-appearance:none; padding-right:40px; }
.selwrap .chev { position:absolute; right:12px; top:50%; transform:translateY(-50%);
                 color:var(--dim); pointer-events:none; }
.qwrap { position:relative; }
.qwrap .qi { position:absolute; left:12px; top:50%; transform:translateY(-50%);
             color:var(--dim); pointer-events:none; }
.qwrap input { padding-left:40px; }
.hit small.st { display:flex; width:fit-content; align-items:center; gap:6px; margin-top:4px;
                padding:3px 10px 3px 8px; border-radius:8px;
                font-size:14px; font-weight:600; color:var(--ink); background:#2a3446; }
.hit small.st-yes { color:var(--on-accent); background:var(--good); }
.hit small.st-no { color:#ffd6d6; background:#5a2a2e; }
.hit button.x { width:44px; height:44px; flex:none; display:grid; place-items:center;
                color:var(--dim); background:transparent; border:1px solid #2c3646; padding:0; }
.hit.asked { box-shadow:inset 3px 0 0 var(--accent); padding-left:10px; }
/* Up next: a title this phone asked for, in the planned badge's green. */
.hit.mine { box-shadow:inset 4px 0 0 var(--good); background:rgba(76,175,80,.16);
            padding-left:10px; padding-right:8px; border-radius:8px; border-top-color:transparent; }
.hit small.ask { display:flex; width:fit-content; align-items:center; gap:5px; margin-top:4px;
                 padding:2px 9px 2px 7px; border-radius:8px; font-size:13px; font-weight:600;
                 color:var(--on-accent); background:var(--accent); }
.hit small.st-done { color:var(--dim); background:transparent; padding-left:0; }
button { font:inherit; font-weight:600; color:var(--on-accent); background:var(--accent);
         border:none; border-radius:10px; padding:9px 14px; cursor:pointer; }
button:focus-visible { outline:2px solid var(--ink); outline-offset:2px; }
button:disabled { opacity:.45; }
.dim { color:var(--dim); }
.tabs { display:flex; gap:6px; margin-bottom:12px; }
.tabs button { flex:1; color:var(--dim); background:var(--card); }
.tabs button.on { color:var(--on-accent); background:var(--accent); }
.wishrow { display:flex; gap:8px; margin-top:6px; }
#msg { position:fixed; left:16px; right:16px; bottom:16px; max-width:528px; margin:0 auto;
       padding:12px 14px; border-radius:12px; font-weight:600; display:none; }
#msg.good { display:block; color:var(--on-accent); background:var(--good); }
#msg.bad { display:block; color:#fff; background:var(--bad); }
#msg.note { display:block; color:var(--ink); background:#2a3446; }
#msg { white-space:pre-line; }
</style></head>
<body><main>
<h1 id="t"></h1>
<div class="card" id="nowcard" hidden><h2 id="nowh"><svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 18V6l10-2v12"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="16.5" cy="16" r="2.5"/></svg><span></span></h2><div id="now"></div></div>
<nav class="tabs" role="tablist">
  <button id="tab_request" type="button" class="on" role="tab" aria-selected="true"
    aria-controls="pane_request"></button>
  <button id="tab_next" type="button" role="tab" aria-selected="false"
    aria-controls="pane_next"></button>
</nav>
<section id="pane_request" role="tabpanel" aria-labelledby="tab_request">
<div class="card" id="minecard" hidden><h2 id="mineh"></h2><div id="mine"></div></div>
<div class="card">
  <div class="selwrap" id="dancewrap" hidden><select id="dance"></select><svg class="i chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 10l5 5 5-5"/></svg></div>
  <div class="qwrap"><svg class="i qi" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/></svg><input id="q" type="search" autocomplete="off" enterkeyhint="search"></div>
  <div id="hits" class="dim"></div>
</div>
<div class="card">
  <label id="wishh" class="dim" for="wish"></label>
  <form class="wishrow" id="wishform">
    <input id="wish" maxlength="__MAX__" autocomplete="off">
    <button id="send" type="submit"></button>
  </form>
</div>
<div class="card">
  <label id="nameh" class="dim" for="name"></label>
  <input id="name" maxlength="__MAX_NAME__" autocomplete="nickname" enterkeyhint="done">
</div>
</section>
<section id="pane_next" role="tabpanel" aria-labelledby="tab_next" hidden>
<div class="card"><div id="next" class="dim"></div></div>
</section>
<div id="msg" role="status" aria-live="polite"></div>
</main>
<script>
"use strict";
const L = __LABELS__;
const MAX_HITS = 40;
const $ = (id) => document.getElementById(id);
const hash = new URLSearchParams(location.hash.slice(1));
let code = hash.get("e") || "";
try {
  if (code) sessionStorage.setItem("guest-code", code);
  else code = sessionStorage.getItem("guest-code") || "";
} catch (e) { /* private mode: the code stays in the address only */ }
// getRandomValues: the page on the Wi-Fi is plain http, and the browser's
// UUID helper only exists on https pages.
function newDevice() {
  const bytes = new Uint8Array(__DEVICE_HEX__ / 2);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}
let device = "";
try { device = localStorage.getItem("guest-device") || ""; } catch (e) { /* private mode */ }
if (!/^[0-9a-f]+$/.test(device) || device.length !== __DEVICE_HEX__) {
  device = newDevice();
  try { localStorage.setItem("guest-device", device); }
  catch (e) { /* private mode: one ID while the page stays open */ }
}
let songs = [];
// How many hits show: MAX_HITS more with each "Show more".
let limit = MAX_HITS;
// Sent, not yet in the server's "Your requests": shown at once as sent.
let pending = [];
let lastMine = [];
// Each request's last states from the server (`keyOf`), to tell a DJ answer once.
let seenStates = new Map();
let msgTimer = 0;
let nowAt = 0;
// A title that ends before the next poll gets a read of its own just after
// its end (the desk tells the new one within 2 s).
let endTimer = 0;

document.title = L.title;
$("t").textContent = L.title;
$("nowh").lastChild.textContent = L.now;
$("tab_request").textContent = L.tab_request;
$("tab_next").textContent = L.tab_next;
$("next").textContent = L.next_empty;
$("q").placeholder = L.search;
$("q").setAttribute("aria-label", L.search);   // a placeholder is no name once typed over
$("dance").setAttribute("aria-label", L.dance);
$("hits").textContent = L.loading;
$("wishh").textContent = L.wish;
$("send").textContent = L.send;
$("mineh").textContent = L.mine;
$("nameh").textContent = L.name;
// The name a guest gave: the phone keeps it for the next visit.
try { $("name").value = localStorage.getItem("guest-name") || ""; } catch (e) { /* private mode */ }
$("name").addEventListener("input", () => {
  try { localStorage.setItem("guest-name", $("name").value.trim()); } catch (e) { /* private mode */ }
});

function fold(s) {
  return s.normalize("NFD").replace(/[\\u0300-\\u036f]/g, "").toLowerCase();
}

// Over the cap: which one, and how many titles it allows.
async function capSaid(r) {
  try {
    const why = await r.json();
    if (why.by === "same") return L.already_asked;   // this phone asked for it already
    const line = why.by === "address" ? L.cap_address : L.cap_phone;
    if (why.cap > 0) return line.replace("{n}", String(why.cap));
  } catch (e) { /* an older desk sends no reason */ }
  return L.cap_reached;
}

// `good`: true green, false red, or a class name of its own ("note").
function say(text, good) {
  const m = $("msg");
  m.textContent = text;
  m.className = typeof good === "string" ? good : (good ? "good" : "bad");
  clearTimeout(msgTimer);
  msgTimer = setTimeout(() => { m.className = ""; }, text.length > 60 ? 8000 : 4000);   // a long line needs time to read
}

function call(path, body) {
  const opt = { headers: { "__HEADER__": code, "__DEVICE_HEADER__": device },
                cache: "no-store" };
  if (body !== undefined) {
    opt.method = "POST";
    opt.headers["Content-Type"] = "application/json";
    opt.body = JSON.stringify(body);
  }
  return fetch(path, opt);
}

// Whether a refusal is about the event code: a new one was made. Past some
// wrong codes the desk answers 429, and says there too that it is the code.
async function codeIsOld(r) {
  if (r.status !== 403 && r.status !== 429) return false;
  try { return (await r.json()).by === "code"; } catch (e) { return false; }
}

async function refusal(r) {
  const status = r.status;
  if (await codeIsOld(r)) return L.old_code;
  if (status === 429) return L.too_many;
  if (status === 409) return L.cap_reached;
  if (status === 410) return L.closed;
  if (status === 403) return L.old_code;
  return L.offline;
}

// The dance filter: "All dances", then every dance the catalog has.
function fillDances() {
  const box = $("dance");
  const picked = box.value;
  const names = [...new Set(songs.map((s) => s.dance).filter(Boolean))]
    .sort((a, b) => a.localeCompare(b));
  box.textContent = "";
  for (const [value, text] of [["", L.all_dances], ...names.map((n) => [n, n])]) {
    const o = document.createElement("option");
    o.value = value;
    o.textContent = text;
    box.append(o);
  }
  box.value = names.includes(picked) ? picked : "";
  $("dancewrap").hidden = names.length < 2;
}

// A dance alone lists its titles; words alone or with it search.
function render() {
  const words = fold($("q").value).split(/\\s+/).filter(Boolean);
  const dance = $("dance").value;
  const box = $("hits");
  box.textContent = "";
  if (!words.length && !dance) return;
  const all = songs.filter((s) => (!dance || s.dance === dance)
                                  && words.every((w) => s.key.includes(w)));
  if (!all.length) { box.textContent = L.no_hits; return; }
  const asked = askedSongs();
  for (const s of all.slice(0, limit)) {
    const row = document.createElement("div");
    row.className = asked.has(s.id) ? "hit asked" : "hit";
    const text = document.createElement("div");
    text.textContent = s.title;
    const sub = document.createElement("small");
    const dance = document.createElement("span");
    dance.className = "d";
    dance.textContent = s.dance;
    sub.append(dance, s.artist && s.dance ? " · " : "", s.artist);
    text.append(sub);
    if (asked.has(s.id)) text.append(askedMark());
    const btn = document.createElement("button");
    btn.textContent = L.request;
    // Sent: the search starts empty for the next title. A dance list
    // without words stays as it is, pages and all.
    btn.onclick = async () => {
      if (await send({ song: s.id }, btn, s.title) && $("q").value) {
        $("q").value = "";
        search();
      }
    };
    row.append(text, btn);
    box.append(row);
  }
  if (all.length > limit) {
    const more = document.createElement("button");
    more.id = "more";
    more.textContent = L.more.replace("{n}", String(all.length - limit));
    more.onclick = () => { limit += MAX_HITS; render(); };
    box.append(more);
  }
}

// New words or another dance: the first page again.
function search() {
  limit = MAX_HITS;
  render();
}

async function send(body, btn, title) {
  btn.disabled = true;
  const name = $("name").value.trim();
  try {
    const r = await call("api/request", name ? { ...body, name } : body);
    if (r.ok) {
      say(L.sent, true);
      pending.push({ title: title || body.text || "", song: body.song, state: "sent" });
      renderMine(lastMine);
      setTimeout(loadNow, 500);
      return true;
    }
    say(r.status === 409 ? await capSaid(r) : await refusal(r), false);
  } catch (e) {
    say(L.offline, false);
  } finally {
    btn.disabled = false;
  }
  return false;
}

async function loadSongs() {
  try {
    const r = await call("api/catalog");
    if (!r.ok) { $("hits").textContent = await refusal(r); return; }
    const data = await r.json();
    songs = (data.songs || []).map(([id, title, artist, dance]) => ({
      id, title, artist, dance, key: fold([title, artist, dance].join(" ")) }));
    $("hits").textContent = "";
    fillDances();
    render();
  } catch (e) {
    $("hits").textContent = L.offline;
    setTimeout(loadSongs, 5000);
  }
}

// The badge on a title this phone asked for, in the hits and up next.
function askedMark() {
  const mark = document.createElement("small");
  mark.className = "ask";
  const word = document.createElement("span");
  word.textContent = L.requested;
  mark.append(icon("sent"), word);
  return mark;
}

let lastNext = [];
function renderNext(next) {
  lastNext = next;
  const box = $("next");
  box.textContent = "";
  if (!next.length) { box.textContent = L.next_empty; return; }
  const asked = askedSongs();
  for (const [dance, title, id] of next) {
    const row = document.createElement("div");
    // A title this phone asked for, coming up: a green row, no badge.
    row.className = id && asked.has(id) ? "hit mine" : "hit";
    const text = document.createElement("div");
    text.textContent = title;
    const sub = document.createElement("small");
    sub.className = "d";
    sub.textContent = dance;
    text.append(sub);
    row.append(text);
    box.append(row);
  }
}

// What the DJ did with a request: its badge colour, and whether a change to
// it is told as a toast.
const ANSWER = { queued: "st-yes", planned: "st-yes", taken: "st-yes", playing: "st-yes",
                 scheduled: "st-yes", dropped: "st-no", played: "st-yes" };

// Each state's line icon: SVG shapes as data, so no markup is ever parsed.
const P = (d) => ["path", { d }];
const RING = ["circle", { cx: 12, cy: 12, r: 8.5 }];
const ICON = {
  play: [["path", { d: "M8 5.5v13l10.5-6.5z", fill: "currentColor" }]],
  next: [P("M4 12h13M13 7l5 5-5 5")],
  list: [P("M9 7h11M9 12h11M9 17h11"), P("M4.5 7h.01M4.5 12h.01M4.5 17h.01")],
  wait: [RING, P("M12 7.5V12l3 2")],
  inbox: [P("M3.5 13.5h4.5l1.5 2.5h5l1.5-2.5h4.5"), P("M5.5 6h13l2 7.5V19h-17v-5.5z")],
  sent: [P("M4 12l16-7.5L13.5 20l-2.5-6.5z"), P("M11 13.5l9-9")],
  no: [RING, P("M6 18L18 6")],
  done: [P("M5 12.5l4.5 4.5L19 7")],
  x: [P("M6 6l12 12M18 6L6 18")],
};
const STATE_ICON = { playing: "play", queued: "next", planned: "next", taken: "list",
                     scheduled: "list", waiting: "wait", inbox: "inbox", sent: "sent",
                     dropped: "no", played: "done" };
const SVG_NS = "http://www.w3.org/2000/svg";
function svgEl(tag, attrs) {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
  return el;
}
function icon(name) {
  const svg = svgEl("svg", { class: "i", viewBox: "0 0 24 24", fill: "none",
    stroke: "currentColor", "stroke-width": 2, "stroke-linecap": "round",
    "stroke-linejoin": "round", "aria-hidden": "true" });
  for (const [tag, attrs] of ICON[name]) svg.append(svgEl(tag, attrs));
  return svg;
}

function stateLine(w) {
  const key = w.state !== "scheduled" || w.in == null ? "state_" + w.state
    : w.in > 0 ? "state_scheduled_in" : "state_scheduled_next";
  let line = (L[key] || "").replace("{n}", String(w.in ?? ""));
  // How soon in time, where the desk could work it out.
  if (w.min) line += " (" + (L.in_minutes || "").replace("{m}", String(w.min)) + ")";
  // Where in the evening: the round the DJ put it in.
  if (w.where) line += " · " + w.where;
  // Dismissed: the DJ's reason, or their own words as they wrote them.
  const why = w.reason === "other" ? (w.note || "") : (L["reason_" + w.reason] || "");
  if (why) line += " — " + why;
  return line;
}

// Which request a row is: two versions of a title share its name.
const keyOf = (w) => w.song || fold(w.title || "");

// A title whose state turned into a DJ answer since the last list is told as
// a toast. The first list after loading tells nothing: it is no news.
function tellAnswers(mine) {
  const before = new Map(seenStates);
  for (const p of pending) if (!before.has(keyOf(p))) before.set(keyOf(p), new Set(["sent"]));
  // The same words asked for again stand twice, each with its own state.
  for (const w of mine) seenStates.set(keyOf(w), new Set());
  const news = [];
  for (const w of mine) {
    const was = before.get(keyOf(w));
    seenStates.get(keyOf(w)).add(w.state);
    if (was === undefined || was.has(w.state) || !ANSWER[w.state]) continue;
    if (w.state === "played" && was.has("playing")) continue;
    news.push({ line: (w.title || "") + ": " + stateLine(w), bad: w.state === "dropped" });
  }
  if (news.length) say(news.map((n) => n.line).join("\\n"), news.every((n) => n.bad) ? "note" : true);
}

// Taking a title or wish back: only while it waits or sits with the DJ.
const TAKE_BACK = new Set(["waiting", "inbox"]);

async function takeBack(w, btn) {
  btn.disabled = true;
  try {
    const r = await call("api/withdraw", w.song ? { song: w.song } : { text: w.title || "" });
    if (r.ok) {
      say(L.taken_back, true);
      seenStates.delete(keyOf(w));
      renderMine(lastMine.filter((x) => x !== w));
      setTimeout(loadNow, 500);
      return;
    }
    say(r.status === 409 ? L.take_back_late : await refusal(r), false);
  } catch (e) {
    say(L.offline, false);
  } finally {
    btn.disabled = false;
  }
}

function renderMine(mine) {
  // A row coming or going above the title list must not move the list
  // under the guest's thumb once they scrolled past "Your requests".
  const below = $("minecard").nextElementSibling;
  const top = below.getBoundingClientRect().top;
  fillMine(mine);
  const moved = below.getBoundingClientRect().top - top;
  if (moved && top < 0) window.scrollBy(0, moved);
}

// The library titles this phone asked for and still waits on or got. A
// dismissed one is not coming, so it is not marked; the server still turns
// a second ask for it away until New code or Reset counts.
function askedSongs() {
  return new Set([...lastMine, ...pending]
    .filter((w) => w.song && w.state !== "dropped").map((w) => w.song));
}

// The asked titles the lists were last drawn with: a request just sent is
// in `pending` already when its list comes here, so a "before" taken here
// would never see it change.
let shownAsked = "";
function fillMine(mine) {
  tellAnswers(mine);
  lastMine = mine;
  const known = new Set(mine.map(keyOf));
  pending = pending.filter((p) => !known.has(keyOf(p)));
  const asked = [...askedSongs()].sort().join(" ");
  if (asked !== shownAsked) {
    shownAsked = asked;
    render();
    renderNext(lastNext);
  }
  const box = $("mine");
  box.textContent = "";
  for (const w of [...mine, ...pending]) {
    const row = document.createElement("div");
    row.className = "hit";
    const text = document.createElement("div");
    text.textContent = w.title || "";
    const sub = document.createElement("small");
    sub.className = "st " + (ANSWER[w.state] || "");
    const line = document.createElement("span");
    line.textContent = stateLine(w);
    sub.append(icon(STATE_ICON[w.state] || "sent"), line);
    text.append(sub);
    row.append(text);
    if (mine.includes(w) && TAKE_BACK.has(w.state)) {
      const x = document.createElement("button");
      x.type = "button";
      x.className = "x";
      x.append(icon("x"));
      x.title = L.take_back;
      x.setAttribute("aria-label", L.take_back + ": " + (w.title || ""));
      x.onclick = () => takeBack(w, x);
      row.append(x);
    }
    box.append(row);
  }
  $("minecard").hidden = !mine.length && !pending.length;
}

// New code on the desk: only a new scan helps, so the page says so once and
// asks no more (each ask costs this network one of its wrong codes).
let outdated = false;
function endPage() {
  outdated = true;
  clearTimeout(endTimer);
  $("nowcard").hidden = true;
  $("next").textContent = L.old_code;
  say(L.old_code, false);
}

async function loadNow() {
  if (outdated) return;
  nowAt = Date.now();
  try {
    const r = await call("api/now");
    if (r.ok) {
      const now = await r.json();
      const box = $("now");
      box.textContent = "";
      if (now.title) {
        const d = document.createElement("span");
        d.textContent = now.dance || "";
        box.append(d, now.title);
      }
      $("nowcard").hidden = !now.title;
      clearTimeout(endTimer);
      if (typeof now.left === "number" && now.left * 1000 < __POLL_MS__)
        endTimer = setTimeout(loadNow, (now.left + 2.5) * 1000);
      renderNext(now.next || []);
      renderMine(now.mine || []);
    } else if (await codeIsOld(r) && !outdated) endPage();
  } catch (e) { /* the next poll tries again */ }
}

function show(next) {
  $("tab_request").className = next ? "" : "on";
  $("tab_next").className = next ? "on" : "";
  $("tab_request").setAttribute("aria-selected", String(!next));
  $("tab_next").setAttribute("aria-selected", String(next));
  $("pane_request").hidden = next;
  $("pane_next").hidden = !next;
  // Fresh on the switch, but flipping back and forth must not spend the
  // read budget the server gives each guest.
  if (next && Date.now() - nowAt > 5000) loadNow();
}

$("tab_request").addEventListener("click", () => show(false));
$("tab_next").addEventListener("click", () => show(true));
$("q").addEventListener("input", search);
$("dance").addEventListener("change", search);
$("wishform").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const text = $("wish").value.trim();
  if (text && await send({ text }, $("send"))) $("wish").value = "";
});
// Nobody looking (screen off, another app): no read spent. Back on the page,
// what changed meanwhile comes at once — unless it was just read.
function poll() { if (!document.hidden) loadNow(); }
document.addEventListener("visibilitychange", () => {
  if (!document.hidden && Date.now() - nowAt > 5000) loadNow();
});
// The new QR code opened in this same tab: only the part after "#" changes.
addEventListener("hashchange", () => location.reload());
loadSongs();
loadNow();
setInterval(poll, __POLL_MS__);
</script>
</body></html>
"""


def guest_page_html(labels: dict) -> str:
    words = page_words(labels, DEFAULT_LABELS)
    # Inside a <script>: a "</" in a translation must not end it.
    blob = json.dumps(words, ensure_ascii=False).replace("</", "<\\/")
    title = (words["title"].replace("&", "&amp;").replace("<", "&lt;")
             .replace(">", "&gt;"))
    return (PAGE.replace("__TITLE__", title).replace("__LABELS__", blob)
            .replace("__LANG__", page_language(labels))
            .replace("__DEVICE_HEADER__", GUEST_DEVICE_HEADER)
            .replace("__DEVICE_HEX__", str(DEVICE_ID_HEX))
            .replace("__HEADER__", GUEST_CODE_HEADER).replace("__MAX_NAME__", str(MAX_NAME))
            .replace("__POLL_MS__", str(POLL_SECS * 1000))
            .replace("__MAX__", str(MAX_WISH)))
