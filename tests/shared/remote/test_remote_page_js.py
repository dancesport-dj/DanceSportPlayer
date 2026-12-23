"""📱 The phone remote's own script, run in a real browser engine: the desk
is stood in for by a stubbed `fetch`, so only the page is under test.

Run:  py -m pytest tests/shared/remote/test_remote_page_js.py -q
"""
import json
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_remotejs_"))

from shared.remote.remote_page import DEFAULT_LABELS, page_html
from tests.web_page_support import close_view, run_page

tearDownModule = close_view

# Stands in for the desk before the page's own script runs. Every call lands
# in `window.sent` ([path, body, pin]) and is answered with `window.answer` (its
# HTTP status) and `window.state`, unless `window.hold` names its path: then its answer waits
# in `window.parked` until a step calls it. The page's own 1 s poll is kept in
# `window.tick` and runs only when a step calls it.
STUB = """window.sent = []; window.parked = [];
window.answer = %(status)d; window.state = %(state)s; window.hold = "";
try { %(pin)s ? localStorage.setItem("dp_pin", %(pin)s) : localStorage.removeItem("dp_pin"); }
catch (e) { /* no storage */ }
window.setInterval = (f) => { window.tick = f; return 0; };
window.fetch = (path, opt) => {
  window.sent.push([path, opt.body ? JSON.parse(opt.body) : null, opt.headers["X-Remote-Pin"]]);
  const reply = (status, state) => ({ ok: status < 300, status, json: () => Promise.resolve(state) });
  if (window.hold && path.endsWith(window.hold)) return new Promise((resolve, reject) => {
    window.parked.push((status, state) => resolve(reply(status, state)));
    if (opt.signal) opt.signal.addEventListener("abort", () => reject(new Error("aborted")));
  });
  return Promise.resolve(reply(window.answer, window.state));
};"""


def _run(steps: list[str], state: dict | None = None, pin: str = "1234", status: int = 200):
    """Load the page, run each of `steps` and return the last one's JSON."""
    stub = STUB % {"status": status, "state": json.dumps(state or {}), "pin": json.dumps(pin)}
    return run_page(page_html(DEFAULT_LABELS), steps, stub)


COMMANDS = "JSON.stringify(sent.filter((s) => s[0] === '/api/cmd').map((s) => s[1]))"


def pads(*ids: str) -> dict:
    """A state whose pads all look the same and differ by their id alone."""
    return {"pads": [{"id": i, "label": "Fanfare", "colour": "", "live": False} for i in ids]}


class PadTest(unittest.TestCase):

    def test_a_tap_names_the_pad_the_phone_shows(self):
        r = _run(["document.querySelectorAll('#pads button')[1].click(); 1", COMMANDS],
                 state=pads("0.0.0.aa", "0.0.1.bb"))
        self.assertEqual(r, [{"cmd": "pad", "pad": "0.0.1.bb"}])

    def test_a_page_that_looks_the_same_gets_its_own_pads(self):
        """Two wall pages with the same labels and colours: after the turn the
        buttons must stand for the new page."""
        r = _run([f"state = {json.dumps(pads('1.0.0.cc'))}; tick(); 1",
                  "document.querySelector('#pads button').click(); 1", COMMANDS],
                 state=pads("0.0.0.aa"))
        self.assertEqual(r, [{"cmd": "pad", "pad": "1.0.0.cc"}])


FORM = """JSON.stringify([!document.getElementById("login").classList.contains("hidden"),
  document.getElementById("msg").textContent])"""


class LoginTest(unittest.TestCase):

    def test_without_a_pin_the_form_shows_at_once(self):
        self.assertEqual(_run([FORM], pin=""), [True, ""])

    def test_wrong_pin_stays_said_while_the_form_waits(self):
        """Review 2026-12-22 (RT4): the next poll, a second later, wiped it."""
        r = _run(["tick(); 1", "tick(); 1", FORM], status=401)
        self.assertEqual(r, [True, DEFAULT_LABELS["wrong"]])


POLLS = "sent.filter((s) => s[0] === '/api/state').length"
SONG = "document.getElementById('song').textContent"


class SlowLinkTest(unittest.TestCase):
    """Review 2026-12-22 (RT6): on a stalled Wi-Fi the polls piled up and took
    the connections a tap needs."""

    def test_one_timed_poll_at_a_time(self):
        r = _run(["hold = '/api/state'; tick(); tick(); tick(); 1", f"String({POLLS})"])
        self.assertEqual(r, 2)      # the one at load, and one that waits

    def test_the_polls_go_on_after_an_answer(self):
        r = _run(["hold = '/api/state'; tick(); 1", "parked[0](200, {}); 1", "tick(); 1",
                  f"String({POLLS})"])
        self.assertEqual(r, 3)

    def test_a_call_without_an_answer_is_given_up(self):
        r = _run(["""(() => { const st = setTimeout; setTimeout = (f, ms) => { window.cut = f; return 0; };
                     hold = '/api/state'; tick(); setTimeout = st; return 1; })()""",
                  "cut(); 1", "JSON.stringify(document.getElementById('msg').textContent)"])
        self.assertEqual(r, DEFAULT_LABELS["offline"])

    def test_the_poll_after_a_command_does_not_wait_for_the_timed_one(self):
        r = _run(["hold = '/api/state'; tick(); 1",
                  "document.querySelector('button[data-cmd=\"next\"]').click(); 1",
                  "parked[1](200, {title: 'New'}); 1", f"JSON.stringify({SONG})"])
        self.assertEqual(r, "New")

    def test_an_older_answer_never_replaces_a_newer_one(self):
        r = _run(["hold = '/api/state'; tick(); 1",
                  "document.querySelector('button[data-cmd=\"next\"]').click(); 1",
                  "parked[1](200, {title: 'New'}); 1", "parked[0](200, {title: 'Old'}); 1",
                  f"JSON.stringify({SONG})"])
        self.assertEqual(r, "New")

    def test_a_late_refusal_of_the_old_pin_keeps_the_new_one(self):
        r = _run(["hold = '/api/state'; tick(); 1",
                  "document.getElementById('pin').value = '5678'; "
                  "document.getElementById('go').click(); 1",
                  "parked[1](200, {}); 1", "parked[0](401, null); 1",
                  "JSON.stringify([pin, document.getElementById('msg').textContent])"])
        self.assertEqual(r, ["5678", ""])


def _thumb(*levels: int) -> str:
    """The volume thumb dragged over `levels` and let go at the last."""
    return """(() => { const v = document.getElementById("vol");
  for (const n of %s) { v.value = n; volSent = 0; v.dispatchEvent(new Event("input")); }
  v.dispatchEvent(new Event("change")); return 1; })()""" % json.dumps(list(levels))


LEVELS = ("JSON.stringify([sent.filter((s) => s[0] === '/api/cmd').map((s) => s[1].level),"
          " document.getElementById('vol').value])")


class VolumeTest(unittest.TestCase):
    """Review 2026-12-22 (RT7): several levels were on their way at once, and
    an older one could reach the desk last."""

    def test_one_level_at_a_time_the_last_one_after_it(self):
        r = _run(["hold = '/api/cmd'; 1", _thumb(40, 50, 60), LEVELS], state={"volume": 0.2})
        self.assertEqual(r, [[0.4], "60"])
        r = _run(["hold = '/api/cmd'; 1", _thumb(40, 50, 60), "parked[0](204, null); 1", LEVELS],
                 state={"volume": 0.2})
        self.assertEqual(r, [[0.4, 0.6], "60"])

    def test_the_thumb_stays_until_the_last_level_is_answered(self):
        """A poll between the release and the desk's answer still has the old level."""
        r = _run(["hold = '/api/cmd'; 1", _thumb(60), "tick(); 1", LEVELS], state={"volume": 0.2})
        self.assertEqual(r, [[0.6], "60"])

    def test_after_the_answer_the_thumb_follows_the_desk_again(self):
        r = _run([_thumb(60), "state = {volume: 0.3}; tick(); 1", LEVELS], state={"volume": 0.2})
        self.assertEqual(r[1], "30")


if __name__ == "__main__":
    unittest.main()
