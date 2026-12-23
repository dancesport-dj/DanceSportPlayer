"""📨 The guest page's own script, run in a real browser engine: the server
is stood in for by a stubbed `fetch`, so only the page is under test."""
import json
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_guestjs_"))

from shared.remote.guest_page import DEFAULT_LABELS, guest_page_html
from tests.web_page_support import close_view, run_page

tearDownModule = close_view

# Stands in for the server before the page's own script runs (a real fetch
# to a closed port could fail late and write "offline" over the hits): the
# catalog holds two titles, a request or withdrawal is answered `status`;
# what the page posts is kept in `window.posted`. Each load starts without a
# guest name: the views share one profile, and with it the phone's storage.
STUB = """window.posted = [];
try { localStorage.removeItem("guest-name"); } catch (e) { /* none */ }
window.fetch = (path, opt) => {
  const asks = path.endsWith("request") || path.endsWith("withdraw");
  if (opt && opt.body) window.posted.push([path, JSON.parse(opt.body)]);
  return Promise.resolve({
    ok: asks ? %(status)d < 300 : true,
    status: asks ? %(status)d : 200,
    json: () => Promise.resolve(path.endsWith("catalog") ? { songs: %(songs)s }
                                : asks ? %(reply)s : {}),
  });
};"""
SONGS = [["a1", "Moon River", "Andy", "Slow Waltz"], ["b2", "Moonlight Samba", "Bea", "Samba"]]


def _run(steps: list[str], status: int = 204, songs=None, reply=None):
    """Load the page, run each of `steps` and return the last one's JSON."""
    stub = STUB % {"status": status, "songs": json.dumps(songs or SONGS),
                   "reply": json.dumps(reply or {})}
    return run_page(guest_page_html(DEFAULT_LABELS), steps, stub)


SEARCH_AND_REQUEST = """(() => {
  const q = document.getElementById("q");
  q.value = "moon river";
  q.dispatchEvent(new Event("input"));
  document.querySelector("#hits button").click();
  return "1";
})()"""

STATE = """JSON.stringify([document.getElementById("q").value,
  document.querySelectorAll("#hits .hit").length])"""


class SearchAfterRequestTest(unittest.TestCase):

    def test_a_sent_request_clears_the_search_for_the_next_one(self):
        """Marcel: the search field was not reset after a request, so the
        next title meant deleting the old words first."""
        r = _run([SEARCH_AND_REQUEST, STATE])
        self.assertEqual(r, ["", 0])

    def test_a_refused_request_keeps_the_search(self):
        r = _run([SEARCH_AND_REQUEST, STATE], status=429)
        self.assertEqual(r, ["moon river", 1])


def _pick(dance: str, words: str = "") -> str:
    return """(() => {
  const d = document.getElementById("dance");
  d.value = %s;
  d.dispatchEvent(new Event("change"));
  const q = document.getElementById("q");
  q.value = %s;
  q.dispatchEvent(new Event("input"));
  return "1";
})()""" % (json.dumps(dance), json.dumps(words))


HITS = """JSON.stringify(Array.from(document.querySelectorAll("#hits .hit div"),
  (d) => d.firstChild.textContent))"""


class DanceFilterTest(unittest.TestCase):
    """Marcel: guests missed a filter for the dance."""

    def test_the_filter_offers_every_dance_after_all_dances(self):
        r = _run(["""JSON.stringify(
  Array.from(document.getElementById("dance").options, (o) => [o.value, o.textContent]))"""])
        self.assertEqual(r, [["", DEFAULT_LABELS["all_dances"]], ["Samba", "Samba"],
                             ["Slow Waltz", "Slow Waltz"]])

    def test_a_dance_alone_lists_its_titles(self):
        r = _run([_pick("Samba"), HITS])
        self.assertEqual(r, ["Moonlight Samba"])

    def test_a_dance_narrows_the_search(self):
        r = _run([_pick("Slow Waltz", "moon"), HITS])
        self.assertEqual(r, ["Moon River"])

    def test_all_dances_and_no_words_list_nothing(self):
        r = _run([_pick(""), HITS])
        self.assertEqual(r, [])

    def test_the_dance_stays_picked_after_a_request(self):
        click = """(() => { document.querySelector("#hits button").click(); return "1"; })()"""
        r = _run([_pick("Samba", "moon"), click,
                  """JSON.stringify([document.getElementById("dance").value,
  document.getElementById("q").value, document.querySelectorAll("#hits .hit").length])"""])
        self.assertEqual(r, ["Samba", "", 1])


MINE = """(() => {
  renderMine([
    { title: "Moon River", state: "dropped", reason: "played" },
    { title: "Fiesta", state: "dropped", reason: "other", note: "<b>After the break</b>" },
    { title: "Samba", state: "dropped" }]);
  return JSON.stringify(Array.from(document.querySelectorAll("#mine small"),
    (s) => s.textContent));
})()"""


class DismissReasonTest(unittest.TestCase):

    def test_the_guest_reads_why_a_request_was_dismissed(self):
        r = _run([MINE])
        dropped = DEFAULT_LABELS["state_dropped"]
        self.assertEqual(r, [f"{dropped} — {DEFAULT_LABELS['reason_played']}",
                             f"{dropped} — <b>After the break</b>",
                             dropped])


MANY = [[f"s{i}", f"Samba {i:03d}", "Bea", "Samba"] for i in range(95)]
MORE = """(() => { document.getElementById("more").click(); return "1"; })()"""
PAGE_STATE = """JSON.stringify([document.querySelectorAll("#hits .hit").length,
  document.getElementById("more") ? document.getElementById("more").textContent : null])"""


class MoreHitsTest(unittest.TestCase):
    """Owner's request, 2026-12-19: a dance with many titles showed only the
    first few, with no sign of the rest."""

    # ===== Acceptance criteria =====

    def test_a_long_list_says_how_many_more_and_shows_them_page_by_page(self):
        r = _run([_pick("Samba"), PAGE_STATE, MORE, PAGE_STATE, MORE, PAGE_STATE], songs=MANY)
        self.assertEqual(r, [95, None])

    def test_the_first_page_names_the_rest(self):
        r = _run([_pick("Samba"), PAGE_STATE], songs=MANY)
        self.assertEqual(r, [40, "Show more (55 left)"])

    def test_one_more_page(self):
        r = _run([_pick("Samba"), MORE, PAGE_STATE], songs=MANY)
        self.assertEqual(r, [80, "Show more (15 left)"])

    # ===== Core behavior =====

    def test_new_words_start_at_the_first_page_again(self):
        r = _run([_pick("Samba"), MORE, _pick("Samba", "samba"), PAGE_STATE], songs=MANY)
        self.assertEqual(r, [40, "Show more (55 left)"])


MINE_NOW = """JSON.stringify(Array.from(document.querySelectorAll("#mine .hit"),
  (h) => [h.firstChild.firstChild.textContent, h.querySelector("small").textContent]))"""


SAID = """document.getElementById("msg").textContent"""


class CapSaidTest(unittest.TestCase):
    """Owner's request, 2026-12-19: say why no more titles go through."""

    def test_a_phone_over_its_cap_reads_how_many_and_that_a_wish_still_works(self):
        r = _run([SEARCH_AND_REQUEST, "JSON.stringify(%s)" % SAID], status=409,
                 reply={"cap": 5, "by": "phone"})
        self.assertEqual(r, DEFAULT_LABELS["cap_phone"].replace("{n}", "5"))

    def test_a_title_asked_for_twice_says_it_was_asked_already(self):
        """Owner's request, 2026-12-20: one guest asks for a title once."""
        r = _run([SEARCH_AND_REQUEST, "JSON.stringify(%s)" % SAID], status=409,
                 reply={"cap": 0, "by": "same"})
        self.assertEqual(r, DEFAULT_LABELS["already_asked"])

    def test_a_network_over_its_cap_says_so(self):
        r = _run([SEARCH_AND_REQUEST, "JSON.stringify(%s)" % SAID], status=409,
                 reply={"cap": 5, "by": "address"})
        self.assertEqual(r, DEFAULT_LABELS["cap_address"].replace("{n}", "5"))

    def test_an_answer_without_a_reason_keeps_the_short_line(self):
        r = _run([SEARCH_AND_REQUEST, "JSON.stringify(%s)" % SAID], status=409)
        self.assertEqual(r, DEFAULT_LABELS["cap_reached"])


class SentAtOnceTest(unittest.TestCase):
    """Owner's request, 2026-12-19: a request did not show under "Your
    requests" right away, which leaves a guest wondering whether it went."""

    def test_a_sent_title_shows_under_your_requests_at_once(self):
        r = _run([SEARCH_AND_REQUEST, MINE_NOW])
        self.assertEqual(r, [["Moon River", DEFAULT_LABELS["state_sent"]]])

    def test_the_servers_word_replaces_the_sent_line(self):
        told = """(() => { renderMine([{ title: "Moon River", song: "a1", state: "inbox" }]); return "1"; })()"""
        r = _run([SEARCH_AND_REQUEST, told, MINE_NOW])
        self.assertEqual(r, [["Moon River", DEFAULT_LABELS["state_inbox"]]])

    def test_a_refused_request_shows_nothing_sent(self):
        r = _run([SEARCH_AND_REQUEST, MINE_NOW], status=429)
        self.assertEqual(r, [])


def _tell(*lists):
    """renderMine each server list in turn, as polls would."""
    return "(() => { %s return \"1\"; })()" % " ".join(
        "renderMine(%s);" % json.dumps(m) for m in lists)


TOAST = """JSON.stringify([document.getElementById("msg").className,
  document.getElementById("msg").textContent])"""
BADGES = """JSON.stringify([...document.querySelectorAll("#mine small")].map((s) => s.className))"""


# Every line the page has said (`say`), from here on.
RECORD_SAID = """(() => { window.said = []; const real = say;
  say = (text, good) => { said.push(text); real(text, good); }; return "1"; })()"""


class SameNameTest(unittest.TestCase):
    """Review 2026-12-22 (RT3): two versions of a title in different states
    brought the first one's toast back at every poll."""

    TWO = [{"title": "Moon River", "song": "a1", "state": "queued", "in": 2},
           {"title": "Moon River", "song": "z9", "state": "waiting"}]

    def test_two_versions_of_a_title_are_told_apart(self):
        first = [{**w, "state": "waiting"} for w in self.TWO]
        r = _run([RECORD_SAID, _tell(first, self.TWO, self.TWO, self.TWO), "JSON.stringify(said)"])
        self.assertEqual(len(r), 1, r)

    def test_the_same_words_answered_twice_are_told_once_each(self):
        first = [{"title": "Happy Birthday", "state": "inbox"},
                 {"title": "Happy Birthday", "state": "dropped"}]
        both = [{"title": "Happy Birthday", "state": "taken"},
                {"title": "Happy Birthday", "state": "dropped"}]
        r = _run([RECORD_SAID, _tell(first, both, both, both), "JSON.stringify(said)"])
        self.assertEqual(len(r), 1, r)

    def test_a_sent_title_shows_beside_another_version_of_it(self):
        other = [{"title": "Moon River", "song": "z9", "state": "waiting"}]
        r = _run([SEARCH_AND_REQUEST, _tell(other), MINE_NOW])
        self.assertEqual(r, [["Moon River", DEFAULT_LABELS["state_waiting"]],
                             ["Moon River", DEFAULT_LABELS["state_sent"]]])


class DjAnswerTest(unittest.TestCase):
    """Owner's request, 2026-12-19: what the DJ did with a request was grey
    small print, easy to miss."""

    def test_each_state_wears_a_badge_by_what_the_dj_did(self):
        r = _run([_tell([{"title": "A", "state": "inbox"}, {"title": "B", "state": "taken"},
                         {"title": "C", "state": "dropped"}, {"title": "D", "state": "played"},
                         {"title": "E", "state": "scheduled"}]),
                  BADGES])
        # Marcel 2026-12-20: played is good news too, green like the others.
        self.assertEqual(r, ["st ", "st st-yes", "st st-no", "st st-yes", "st st-yes"])

    def test_each_state_carries_its_line_icon(self):
        # Owner's request, 2026-12-20: the drafts' icons on the page, its own blue kept.
        shapes = """JSON.stringify([...document.querySelectorAll("#mine small")].map(
          (s) => [s.querySelector("svg.i") ? s.querySelector("svg.i").childElementCount : 0,
                  s.textContent]))"""
        r = _run([_tell([{"title": "A", "state": "waiting"}, {"title": "B", "state": "played"}]),
                  shapes])
        self.assertEqual(r, [[2, DEFAULT_LABELS["state_waiting"]],
                             [1, DEFAULT_LABELS["state_played"]]])

    def test_a_scheduled_title_says_how_soon_and_where(self):
        lines = """JSON.stringify([...document.querySelectorAll("#mine small")].map((s) => s.textContent))"""
        r = _run([_tell([{"title": "A", "state": "scheduled", "in": 4, "where": "Round 2"},
                         {"title": "B", "state": "scheduled", "where": "Final"},
                         {"title": "C", "state": "taken"}]), lines])
        self.assertEqual(r, [DEFAULT_LABELS["state_scheduled_in"].replace("{n}", "4") + " · Round 2",
                             DEFAULT_LABELS["state_scheduled"] + " · Final",
                             "On the DJ's wishlist"])

    def test_first_in_a_list_not_yet_playing_reads_up_next(self):
        lines = """JSON.stringify([...document.querySelectorAll("#mine small")].map((s) => s.textContent))"""
        r = _run([_tell([{"title": "A", "state": "scheduled", "in": 0, "where": "Final"}]), lines])
        self.assertEqual(r, [DEFAULT_LABELS["state_scheduled_next"] + " · Final"])

    def test_a_time_estimate_follows_the_song_count(self):
        """Owner's request, 2026-12-20: beside "in about N songs", a time."""
        lines = """JSON.stringify([...document.querySelectorAll("#mine small")].map((s) => s.textContent))"""
        r = _run([_tell([{"title": "A", "state": "scheduled", "in": 4, "min": 13, "where": "R2"},
                         {"title": "B", "state": "queued", "in": 2, "min": 5}]), lines])
        self.assertEqual(r, [DEFAULT_LABELS["state_scheduled_in"].replace("{n}", "4")
                             + " (≈ 13 min) · R2",
                             DEFAULT_LABELS["state_queued"].replace("{n}", "2") + " (≈ 5 min)"])

    def test_a_new_answer_is_told_as_a_toast(self):
        r = _run([_tell([{"title": "A", "state": "inbox"}], [{"title": "A", "state": "taken"}]),
                  TOAST])
        self.assertEqual(r, ["good", "A: " + DEFAULT_LABELS["state_taken"]])

    def test_a_dismissal_is_told_without_alarm(self):
        r = _run([_tell([{"title": "A", "state": "inbox"}],
                        [{"title": "A", "state": "dropped", "reason": "missing"}]), TOAST])
        self.assertEqual(r, ["note", "A: %s — %s" % (DEFAULT_LABELS["state_dropped"],
                                                    DEFAULT_LABELS["reason_missing"])])

    def test_the_first_list_after_loading_tells_nothing(self):
        r = _run([_tell([{"title": "A", "state": "taken"}]), TOAST])
        self.assertEqual(r, ["", ""])

    def test_played_right_after_playing_is_no_news(self):
        r = _run([_tell([{"title": "A", "state": "playing"}],
                        [{"title": "A", "state": "played"}]), TOAST])
        self.assertEqual(r, ["", ""])

    def test_a_sent_title_already_planned_is_told(self):
        planned = [{"title": "Moon River", "song": "a1", "state": "planned", "in": 3}]
        r = _run([SEARCH_AND_REQUEST, _tell(planned), TOAST])
        self.assertEqual(r, ["good", "Moon River: "
                             + DEFAULT_LABELS["state_planned"].replace("{n}", "3")])


TAKE_BACK_ROWS = [{"title": "Moon River", "song": "a1", "state": "waiting"},
                  {"title": "Happy Birthday", "state": "inbox"},
                  {"title": "Moonlight Samba", "song": "b2", "state": "queued"},
                  {"title": "Old Song", "song": "c3", "state": "dropped"}]
X_ROWS = """JSON.stringify([...document.querySelectorAll("#mine .hit")].map(
  (r) => [r.querySelector("div").firstChild.textContent, !!r.querySelector("button.x")]))"""


def _click_x(n: int) -> str:
    return """(() => { document.querySelectorAll("#mine button.x")[%d].click(); return "1"; })()""" % n


class TakeBackTest(unittest.TestCase):
    """Owner's request, 2026-12-19: a guest takes back a request that still
    sits with the DJ."""

    def test_only_a_waiting_title_or_one_in_the_inbox_offers_the_cross(self):
        r = _run([_tell(TAKE_BACK_ROWS), X_ROWS])
        self.assertEqual(r, [["Moon River", True], ["Happy Birthday", True],
                             ["Moonlight Samba", False], ["Old Song", False]])

    def test_a_title_just_sent_offers_no_cross_yet(self):
        r = _run([SEARCH_AND_REQUEST, X_ROWS])
        self.assertEqual(r, [["Moon River", False]])

    def test_the_cross_sends_the_title_or_the_words_and_the_row_goes(self):
        r = _run([_tell(TAKE_BACK_ROWS), _click_x(1), _click_x(0),
                  """JSON.stringify([window.posted, %s])""" % X_ROWS.replace("JSON.stringify(", "(")])
        self.assertEqual(r[0], [["api/withdraw", {"text": "Happy Birthday"}],
                                ["api/withdraw", {"song": "a1"}]])
        self.assertEqual(r[1], [["Moonlight Samba", False], ["Old Song", False]])

    def test_taken_back_is_said(self):
        r = _run([_tell(TAKE_BACK_ROWS), _click_x(0), TOAST])
        self.assertEqual(r, ["good", DEFAULT_LABELS["taken_back"]])

    def test_too_late_is_said_and_the_row_stays(self):
        r = _run([_tell(TAKE_BACK_ROWS), _click_x(0), TOAST], status=409)
        self.assertEqual(r, ["bad", DEFAULT_LABELS["take_back_late"]])


# Where the 51st title of the list sits on screen, and how many titles show.
ROW_50 = """(() => {
  const row = Array.from(document.querySelectorAll("#hits .hit"))
    .find((h) => h.textContent.startsWith("Samba 050"));
  return JSON.stringify([Math.round(row.getBoundingClientRect().top),
    document.querySelectorAll("#hits .hit").length]);
})()"""
SCROLL_TO_50 = """(() => {
  const row = Array.from(document.querySelectorAll("#hits .hit"))
    .find((h) => h.textContent.startsWith("Samba 050"));
  window.scrollTo(0, row.offsetTop - 300);
  return "1";
})()"""
REQUEST_50 = """(() => {
  Array.from(document.querySelectorAll("#hits .hit"))
    .find((h) => h.textContent.startsWith("Samba 050")).querySelector("button").click();
  return "1";
})()"""
# The page reads its requests again half a second after one was sent.
READ_AFTER_SENT = "runTimers(500); 1"


class ListStaysPutTest(unittest.TestCase):
    """Owner's request, 2026-12-20: the row a request adds under "Your
    requests" pushed the title list down under the guest's thumb."""

    def test_the_requested_title_stays_where_it_was(self):
        r = _run([_pick("Samba"), MORE, SCROLL_TO_50, ROW_50], songs=MANY)
        after = _run([_pick("Samba"), MORE, SCROLL_TO_50, REQUEST_50,
                      READ_AFTER_SENT, ROW_50], songs=MANY)
        self.assertEqual(after, r)

    def test_a_dance_list_keeps_its_pages_after_a_request(self):
        r = _run([_pick("Samba"), MORE, SCROLL_TO_50, REQUEST_50, READ_AFTER_SENT, ROW_50],
                 songs=MANY)
        self.assertEqual(r[1], 80)


MARKED = """JSON.stringify(Array.from(document.querySelectorAll("#hits .hit"),
  (h) => [h.firstChild.firstChild.textContent, h.classList.contains("asked"),
          h.querySelector("small.ask") ? h.querySelector("small.ask").textContent : ""]))"""
SEARCH_MOON = """(() => {
  const q = document.getElementById("q");
  q.value = "moon";
  q.dispatchEvent(new Event("input"));
  return "1";
})()"""


class AskedMarkTest(unittest.TestCase):
    """Owner's request, 2026-12-20: a title this phone asked for stands out
    in the title list."""

    def test_a_requested_title_is_marked_in_the_list(self):
        r = _run([SEARCH_MOON, """(() => { document.querySelector("#hits button").click();
                                          return "1"; })()""", SEARCH_MOON, MARKED])
        self.assertEqual(r, [["Moon River", True, DEFAULT_LABELS["requested"]],
                             ["Moonlight Samba", False, ""]])

    def test_a_title_requested_from_a_dance_list_is_marked_at_once(self):
        """Owner's report, 2026-12-20: the mark came only for titles asked
        before, not on the tap; a dance list without words was not drawn
        again after a request."""
        click = """(() => { document.querySelector("#hits button").click(); return "1"; })()"""
        r = _run([_pick("Samba"), click, MARKED])
        self.assertEqual(r, [["Moonlight Samba", True, DEFAULT_LABELS["requested"]]])

    def test_a_requested_title_coming_up_is_marked_in_up_next(self):
        """Owner's request, 2026-12-20: the guest sees their title among the
        next ones, as a green row like the planned badge, not the
        "Requested" badge of the title list."""
        up_next = """JSON.stringify([...document.querySelectorAll("#next .hit")].map(
  (h) => [h.firstChild.firstChild.textContent, h.classList.contains("mine"),
          !!h.querySelector("small.ask")]))"""
        mine = [{"title": "Moonlight Samba", "song": "b2", "state": "taken"}]
        r = _run([_tell(mine), """(() => { renderNext([["Samba", "Moonlight Samba", "b2"],
  ["Slow Waltz", "Moon River", "a1"], ["Tango", "Other"]]); return "1"; })()""", up_next])
        self.assertEqual(r, [["Moonlight Samba", True, False], ["Moon River", False, False],
                             ["Other", False, False]])

    def test_the_up_next_mark_is_the_planned_green(self):
        colour = """(() => { renderNext([["Samba", "Moonlight Samba", "b2"]]);
  const row = document.querySelector("#next .hit.mine");
  return JSON.stringify([getComputedStyle(row).boxShadow.includes("rgb(76, 175, 80)"),
                         getComputedStyle(row).backgroundColor]); })()"""
        mine = [{"title": "Moonlight Samba", "song": "b2", "state": "taken"}]
        bar, ground = _run([_tell(mine), colour])
        self.assertTrue(bar)
        self.assertNotIn(ground, ("rgba(0, 0, 0, 0)", "transparent"))

    def test_up_next_marks_a_title_the_moment_it_is_requested(self):
        up_next = """JSON.stringify([...document.querySelectorAll("#next .hit")].map(
  (h) => h.classList.contains("mine")))"""
        click = """(() => { renderNext([["Samba", "Moonlight Samba", "b2"]]);
  document.querySelector("#hits button").click(); return "1"; })()"""
        r = _run([_pick("Samba"), click, up_next])
        self.assertEqual(r, [True])

    def test_the_servers_list_marks_it_and_a_dismissal_unmarks_it(self):
        mine = [{"title": "Moonlight Samba", "song": "b2", "state": "taken"},
                {"title": "Moon River", "song": "a1", "state": "dropped"}]
        r = _run([SEARCH_MOON, _tell(mine), MARKED])
        self.assertEqual([row[:2] for row in r], [["Moon River", False],
                                                  ["Moonlight Samba", True]])


NAME_AND_REQUEST = """(() => {
  const n = document.getElementById("name");
  n.value = "  Anna ";
  n.dispatchEvent(new Event("input"));
  return "1";
})()"""


class GuestNameTest(unittest.TestCase):
    """Owner's request, 2026-12-20: a guest may give a name with their
    requests; it is optional and the phone keeps it."""

    def test_a_given_name_goes_with_the_request_and_is_kept(self):
        r = _run([NAME_AND_REQUEST, SEARCH_AND_REQUEST,
                  """JSON.stringify([window.posted, localStorage.getItem("guest-name")])"""])
        self.assertEqual(r, [[["api/request", {"song": "a1", "name": "Anna"}]], "Anna"])

    def test_no_name_sends_none(self):
        r = _run([SEARCH_AND_REQUEST, "JSON.stringify(window.posted)"])
        self.assertEqual(r, [["api/request", {"song": "a1"}]])

    def test_the_field_is_labelled_as_optional(self):
        r = _run(["""JSON.stringify(document.querySelector("label[for=name]").textContent)"""])
        self.assertEqual(r, DEFAULT_LABELS["name"])


# Counts the page's reads of what plays from here on.
COUNT_NOW = """(() => { window.nowReads = 0; const real = window.fetch;
  window.fetch = (path, opt) => { if (path.endsWith("api/now")) window.nowReads += 1;
                                  return real(path, opt); };
  return "1"; })()"""


def _screen(hidden: bool) -> str:
    """The phone's screen goes off (or another app comes up), or back."""
    return """(() => { Object.defineProperty(document, "hidden",
  { configurable: true, get: () => %s });
  document.dispatchEvent(new Event("visibilitychange")); return "1"; })()""" % (
        "true" if hidden else "false")


class FreshNewsTest(unittest.TestCase):
    """Owner's request, 2026-12-20: guests waited too long for news. The page
    polls every 10 s, not while nobody looks, and at once on coming back."""

    def test_the_page_polls_every_ten_seconds(self):
        html = guest_page_html(DEFAULT_LABELS)
        self.assertIn("setInterval(poll, 10000)", html)

    def test_no_poll_while_the_screen_is_off(self):
        r = _run([COUNT_NOW, _screen(True), "(() => { poll(); return String(nowReads); })()"])
        self.assertEqual(r, 0)

    def test_a_poll_while_the_page_is_seen_reads(self):
        r = _run([COUNT_NOW, "(() => { poll(); return String(nowReads); })()"])
        self.assertEqual(r, 1)

    def test_coming_back_reads_at_once(self):
        r = _run([COUNT_NOW, _screen(True), "(() => { nowAt = 0; return '1'; })()",
                  _screen(False), "String(nowReads)"])
        self.assertEqual(r, 1)

    def test_coming_back_right_after_a_read_spends_nothing(self):
        r = _run([COUNT_NOW, _screen(True), "(() => { nowAt = Date.now(); return '1'; })()",
                  _screen(False), "String(nowReads)"])
        self.assertEqual(r, 0)


def _end_timer(left) -> str:
    """The server says the title on air has `left` seconds; the page reads
    once more. Returns the delays (ms) of the reads the page timed for later."""
    return """(() => { window.delays = []; const st = window.setTimeout;
  window.setTimeout = (f, ms) => { if (f === loadNow) delays.push(ms); return st(f, ms); };
  window.fetch = () => Promise.resolve({ ok: true, status: 200,
    json: () => Promise.resolve({ title: "Moon River", left: %s }) });
  loadNow(); return "1"; })()""" % json.dumps(left)


class TitleEndTest(unittest.TestCase):
    """Owner's report, 2026-12-20: the next title showed late. A title that
    ends before the next poll gets a read of its own, just after its end."""

    def test_a_title_ending_before_the_next_poll_is_read_again_after_it(self):
        r = _run([_end_timer(4), "JSON.stringify(delays)"])
        self.assertEqual(r, [6500])

    def test_a_title_ending_after_the_next_poll_leaves_it_to_the_poll(self):
        r = _run([_end_timer(45), "JSON.stringify(delays)"])
        self.assertEqual(r, [])

    def test_nothing_on_air_times_nothing(self):
        r = _run([_end_timer(None), "JSON.stringify(delays)"])
        self.assertEqual(r, [])


def _answers(status: int, body: dict) -> str:
    """The server answers every call like this from here on."""
    return """(() => { window.fetch = (path) => { if (path.endsWith("api/now")) window.nowReads += 1;
    return Promise.resolve({ ok: false, status: %d, json: () => Promise.resolve(%s) }); };
  window.nowReads = 0; return "1"; })()""" % (status, json.dumps(body))


ON_AIR = """(() => { window.fetch = () => Promise.resolve({ ok: true, status: 200,
    json: () => Promise.resolve({ title: "Moon River", next: [["Samba", "Fiesta", "b2"]] }) });
  loadNow(); return "1"; })()"""
POLL = "(() => { poll(); return '1'; })()"


class OldCodeTest(unittest.TestCase):
    """Review 2026-12-22 (RT11): after New code an open page froze, kept
    spending wrong codes, and at last told the guest to wait."""

    # ===== Acceptance criteria =====

    def test_an_open_page_says_once_that_its_code_is_old_and_stops_asking(self):
        for status in (403, 429):
            with self.subTest(status=status):
                r = _run([ON_AIR, RECORD_SAID, _answers(status, {"by": "code"}), POLL, POLL, POLL,
                          """JSON.stringify([said, nowReads, document.getElementById("nowcard").hidden,
                               document.getElementById("next").textContent])"""])
                old = DEFAULT_LABELS["old_code"]
                self.assertEqual(r, [[old], 1, True, old])

    def test_a_request_over_the_wrong_codes_says_scan_not_wait(self):
        r = _run([_answers(429, {"by": "code"}), SEARCH_AND_REQUEST, TOAST])
        self.assertEqual(r, ["bad", DEFAULT_LABELS["old_code"]])

    # ===== Core behavior =====

    def test_no_later_read_asks_again(self):
        r = _run([ON_AIR, _answers(403, {"by": "code"}), POLL,
                  "(() => { nowAt = 0; show(true); loadNow(); return '1'; })()", _screen(True),
                  "(() => { nowAt = 0; return '1'; })()", _screen(False), "String(nowReads)"])
        self.assertEqual(r, 1)

    def test_a_spent_read_budget_keeps_polling_and_says_nothing(self):
        r = _run([ON_AIR, RECORD_SAID, _answers(429, {}), POLL, POLL,
                  """JSON.stringify([said, nowReads, document.getElementById("nowcard").hidden])"""])
        self.assertEqual(r, [[], 2, False])


if __name__ == "__main__":
    unittest.main()
