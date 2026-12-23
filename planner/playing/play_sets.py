"""The play values both sides read: the 🎉 party / 🏆 tournament sets and the
play-length ladder.

No Qt. The ▶ player applies these values and ⚙ Settings edits them, so they
live below both: gui/ never imports player/ (tests/app/test_layering.py).
"""
import contextlib
from collections.abc import Mapping
from dataclasses import dataclass

from planner import i18n
from planner.dances import TOURNAMENT_ORDER
from planner.models import RoundName, round_name_kind


@dataclass(frozen=True)
class PlaySet:
    """The values the ▶ play panel takes in one go (`apply_play_set`).

    Only the first three are always there. The others are None in a list
    stored before they joined the set, and None leaves that control alone.
    Built as `PlaySet(**values)`, so a misspelled key fails right there.
    """
    secs: int
    advance: bool
    pause_off: bool
    announce: bool | None = None
    fade: float | None = None
    xfade: float | None = None
    xfade_on: bool | None = None
    xfade_curve: str | None = None
    fade_inside: bool | None = None
    pause_secs: int | None = None

# 🎉 What a party needs, as opposed to a tournament heat: every title to its
# own end, one after the other, with nothing in between. Nothing spoken:
# without a pause the announcement would land on top of the music. The 🔀
# crossfade stands ready at 4 s, the length UltraMixer starts on, but is off:
# Marcel's party runs title after title, each faded within its length.
# `fade_inside`: the fade-out ends AT the play length (1:45 is silent at 1:45);
# off, the title plays its full length and fades after it.
PARTY_SET = {"secs": 0, "fade": 3.0, "fade_inside": True, "advance": True,
              "pause_off": True, "pause_secs": 3,
              "announce": False,
              "xfade": 4.0, "xfade_on": False, "xfade_curve": "equal"}

# 🔀 The crossfade has a switch of its own, and its seconds stay where they are
# while it is off — so switching it on comes up on a length worth hearing, not
# on the 0.5 s a spin box above an "off" would step to. 4 s is that length.
XFADE_DEFAULT_SECS = 4.0
XFADE_MIN_SECS = 0.5
XFADE_MAX_SECS = 10.0
# The shapes a crossfade can take, by the name a set stores
# (shared.audio.playback.crossfade_levels draws and ramps them). Equal power first:
# two unrelated songs add in power, so it is the one without a dip.
XFADE_CURVES = ("equal", "linear", "scurve")

# 🏆 …and what a competition heat needs: the TSO play length — 1:45, and a
# 3 s ramp AFTER it (Marcel found 1.5 s too abrupt on the floor; the full
# length is danced, then faded) —
# and every title started by the operator: no advancing, no pause running on by
# itself and no voice. The Paso Doble has values of its own
# in this set, see `_TOURNAMENT_PD`.
TOURNAMENT_SET = {"secs": 105, "fade": 3, "fade_inside": False,
                   "advance": False,
                   "pause_off": True, "announce": False,
                   "xfade": XFADE_DEFAULT_SECS,
                   "xfade_on": False, "xfade_curve": "equal"}

# 🏃 …and a training: the party's way of playing, but with a pause of 25 s
# between the titles to talk, change and take position. Both it and the
# 🎉 party carry `pause_secs`, the pause's length (the party's is off, and
# greyed in ⚙ Settings, until "No pause" is unticked); a heat has no pause.
TRAINING_SET = dict(PARTY_SET, pause_off=False, pause_secs=25)
PAUSE_MAX_SECS = 120   # the panel's own spin box

# Every set is only a default: ⚙ Settings → 🎛 Playsets writes the user's own
# values under these keys, one dict per set.
SET_KEYS = {"party": ("party_set", PARTY_SET),
             "tournament": ("tournament_set", TOURNAMENT_SET),
             "training": ("training_set", TRAINING_SET)}
# …and the 🏆 set's per-dance lengths, see `dance_secs_of`. Shipped as Marcel
# plays a heat: 1:30 for the Waltzes, the Quickstep and the Jive, 1:37 for the
# rest. The Paso Doble plays in full (0) — Marcel: "default tournent set for
# paso is full"; the set's 1:45 would cut it before its music ends.
DANCE_SECS_KEY = "tournament_dance_secs"
DANCE_SECS = {"LW": 90, "TG": 97, "WW": 90, "SF": 97, "QS": 90,
               "SA": 97, "CC": 97, "RB": 97, "PD": 0, "JI": 90}
# …and, on top of those, a dance's length in one kind of round — a final
# Waltz at 2:00 where the Vorrunde ran 1:30. Marcel: equal per dance within
# a round, may change between rounds, "but must not": so nothing is shipped,
# and a (round, dance) without one runs on the dance's length. See
# `round_dance_secs_of` and `round_kind`.
ROUND_DANCE_SECS_KEY = "tournament_round_dance_secs"
ROUND_KINDS = ("first", "inter", "semi", "final")
# …and the Paso Doble's pick per kind of round: 0 = full, 1 or 2 = after that
# highlight. Marcel: "highlight3 = full for finals and 2 vor vorrunde" — a 3rd
# highlight is the music's end, so it is no pick of its own. See
# `round_pd_n_of`.
ROUND_PD_KEY = "tournament_round_pd_n"
ROUND_PD_PICKS = (0, 1, 2)

# The TSO pitch, per set: on for a heat, where every title of a round is pitched
# to the dance's mean tempo, and off for a party, where the next song is a
# different dance at whatever tempo it was recorded at. Kept out of the dicts
# above because the toggle sits on the player card and not on the panel, so it
# cannot ride along in `apply_play_set` — it IS stored in the same set, though.
SET_TSO = {"party": False, "tournament": True, "training": False}

# 🛋 Gemütlich: where a party would rather not dance the fast end of a dance.
# Marcel: replace the TSO button in the party set with one that holds each
# dance to a top tempo of its own (Jive T41 instead of T43; Quickstep and
# Discofox too). Off in every set until switched on, like the TSO pitch, and
# stored in the same set; the top tempo per dance is `gemuetlich_max_of`.
SET_GEMUETLICH = {"party": False, "tournament": False, "training": False}
# Every dance the app knows, the tournament ten first (Marcel: "for all dances").
GEMUETLICH_DANCES = TOURNAMENT_ORDER + ("SALSA", "DISCOFOX", "BACHATA", "WCS", "KIZOMBA",
                                        "FORRO", "TANGOARG", "BW", "LD")
# Only the ones Marcel named; the rest have no limit until the settings give one.
# Later: "default of QS T50 and WW T58, DF T30".
GEMUETLICH_MAX = {"JI": 41.0, "QS": 50.0, "WW": 58.0, "DISCOFOX": 30.0}

# ❓ …and whether a double-click on another title asks before it stops the one
# playing: on in both, a stray click cuts the floor at a party as at a heat.
# Kept out of the dicts above like the TSO pitch: Marcel wants no switch for it
# on the panel, so `apply_play_set` has no place for it. Stored in the same set.
SET_ASK = {"party": True, "tournament": True, "training": True}

# 🐂 …and the Paso Doble of a heat: a stop at the 2nd highlight (Marcel,
# 2026-12-06: on by default; it was off while the detection was new — "it can
# be buggy"; a round's own pick, `round_pd_n_of`, still comes first), and no
# 'Start after' wait, the chairman's call being the wait. Kept out of
# `_TOURNAMENT_SET` like the TSO pitch, for the same reason: `apply_play_set`
# has no place for them, the panel's 🐂 row owns them. Stored in the same set.
TOURNAMENT_PD = {"pd_stop": True, "pd_n": 2, "pd_delay": 0}
# 🎉 …and the Paso Doble of a party: Marcel: "there we normally only want
# playing paso till second highlight and wait 3 seconds before starting" —
# the couples take their position. Later: "set start after default to 1s".
PARTY_PD = {"pd_stop": True, "pd_n": 2, "pd_delay": 1}
# 🏃 …and of a training: the music starts 2 s after the Paso Doble is called.
TRAINING_PD = dict(PARTY_PD, pd_delay=2)
SET_PD = {"party": PARTY_PD, "tournament": TOURNAMENT_PD, "training": TRAINING_PD}
# The ranges of the panel's own spin boxes (player.widgets.play_mode_setup).
PD_RANGES = {"pd_n": (1, 3), "pd_delay": (0, 60)}


def play_set_of(settings: dict, which: str) -> dict:
    """The configured values of the 🎉 party / 🏆 tournament set.

    Per FIELD fallback, not per dict: a settings file written before a field
    joined the set still yields a complete set instead of an empty one, and a
    hand-edited value of the wrong type cannot break the button.
    """
    key, default = SET_KEYS[which]
    stored = settings.get(key)
    stored = upgrade_xfade(stored) if isinstance(stored, dict) else {}
    return {k: clean_play_value(k, stored.get(k, fallback), fallback)
            for k, fallback in default.items()}


def clean_play_value(key: str, value, fallback):
    """One value of a play set, typed and clamped to what the panel can
    show — `fallback` where it cannot be read."""
    try:
        if key == "secs":
            # 0 = full, as in dance_secs_of; a length to what can be typed.
            secs = int(value)
            return 0 if secs <= 0 else max(LEN_TYPED_MIN, min(LEN_TYPED_MAX, secs))
        if key == "fade":
            # Clamped to the spin box's own range: a hand-edited 99 would
            # otherwise ramp a whole heat down to nothing.
            return max(0.0, min(10.0, float(value)))
        if key == "pause_secs":
            return max(0, min(PAUSE_MAX_SECS, int(value)))
        if key == "xfade":
            return max(XFADE_MIN_SECS, min(XFADE_MAX_SECS, float(value)))
        if key == "xfade_curve":
            return value if value in XFADE_CURVES else fallback
        return bool(value)
    except (TypeError, ValueError, OverflowError):
        return fallback


# 🐂 A list's own Paso Doble pick per kind of round, turned on the panel over
# the round's pick in ⚙ Settings: round kind → highlight.
ROUND_PD_OWN_KEY = "pd_round_n"

# A list's values the panel has no control for: 🎚 the TSO pitch sits on the
# player card, ❓ the double-click ask only in ⚙ Settings → 🎛 Playsets, and
# 🐂 the list's own round picks, which the spin shows only over their round.
OFF_PANEL_KEYS = ("tso", "gemuetlich", "dblclick_ask", ROUND_PD_OWN_KEY,
                  "celebrate")

# What a value falls back to when it cannot be read and the list has none
# yet. 🥇 `celebrate` None = the hand has not touched the switch: the 🏆 set's
# finals follow ⚙ Settings, every other list celebrates nowhere.
PLAY_VALUE_DEFAULTS = {**PARTY_SET, "tso": False, "gemuetlich": False,
                       "dblclick_ask": True, "celebrate": None, ROUND_PD_OWN_KEY: {}}
OFF_PANEL_BOOLS = ("tso", "gemuetlich", "dblclick_ask")

# 🔊 Equalize volume and ▶️ Double-click starts the title were list values
# until 2026-12-11. They are ⚙ Settings → 🔊 Sound and ▶ Player now, one for the
# whole app (Marcel: they "are normally not changed regularly"). A list saved
# before still carries them: they are dropped on load, or a `PlaySet(**vals)`
# built from it would fail on the unknown key.
RETIRED_PLAY_KEYS = ("loudness", "dblclick")


def clean_off_panel_value(key: str, value, fallback):
    """One of a list's values the panel does not show, typed like its readers
    expect it — `fallback` where it cannot be read. Keys nobody here knows (a
    newer build's) pass unchanged."""
    if key in OFF_PANEL_BOOLS:
        return bool(value)
    if key == "celebrate":
        return value if value is None or isinstance(value, bool) else fallback
    if key == ROUND_PD_OWN_KEY:
        if not isinstance(value, dict):
            return fallback
        return {k: v for k, v in value.items() if isinstance(k, str) and isinstance(v, int)}
    return value


class PlayValues(Mapping):
    """The play values ONE list runs with, clean whichever way they came in.

    Read like a dict (`vals["secs"]`, `.get`, `in`, `dict(vals)`). Written only
    through `set` / `update` / `pop`: each value is typed and clamped on the
    way in (`clean_play_value` for the panel's keys, `clean_off_panel_value`
    for the rest), and one that cannot be read keeps the list's current value,
    or the default where it has none. A damaged autosave, a hand-edited file
    or a caller in a hurry can no longer put a `"secs": None` in front of a
    reader. `as_dict()` is the plain copy to save."""

    def __init__(self, seed: Mapping | None = None):
        self.by_key: dict = {}
        self.update(seed or {})
        for key in ("celebrate", "gemuetlich"):
            if key not in self.by_key:
                self.by_key[key] = PLAY_VALUE_DEFAULTS[key]

    def __getitem__(self, key):
        return self.by_key[key]

    def __iter__(self):
        return iter(self.by_key)

    def __len__(self) -> int:
        return len(self.by_key)

    def __repr__(self) -> str:
        return f"PlayValues({self.by_key!r})"

    def set(self, key: str, value) -> None:
        fallback = self.by_key.get(key, PLAY_VALUE_DEFAULTS.get(key))
        if key in PARTY_SET:
            self.by_key[key] = clean_play_value(key, value, fallback)
        else:
            self.by_key[key] = clean_off_panel_value(key, value, fallback)

    def update(self, values: Mapping) -> None:
        for key, value in dict(values).items():
            if key not in RETIRED_PLAY_KEYS:
                self.set(key, value)

    def pop(self, key: str, default=None):
        return self.by_key.pop(key, default)

    def as_dict(self) -> dict:
        out = dict(self.by_key)
        if isinstance(out.get(ROUND_PD_OWN_KEY), dict):
            out[ROUND_PD_OWN_KEY] = dict(out[ROUND_PD_OWN_KEY])
        return out


def upgrade_xfade(vals: dict) -> dict:
    """🔀 Play values saved before the crossfade had its own switch, brought
    onto it — a copy, the argument is left alone.

    Back then 0 s WAS off: such a value becomes the switch off over the
    default length, any other one the switch on over that length. Values that
    already carry the switch, or no crossfade at all, come back unchanged."""
    if "xfade" not in vals or "xfade_on" in vals:
        return dict(vals)
    out = dict(vals)
    try:
        secs = float(vals["xfade"] or 0)
    except (TypeError, ValueError, OverflowError):
        secs = 0.0
    out["xfade_on"] = secs > 0
    if secs <= 0:
        out["xfade"] = XFADE_DEFAULT_SECS
    return out


def same_play_values(a: dict, b: dict) -> bool:
    """Whether two sets of play values play the same. The crossfade's seconds
    and curve do not count while its switch is off — nothing of them is heard."""
    def heard(vals: dict) -> dict:
        vals = dict(vals)
        if not vals.get("xfade_on", False):
            vals.pop("xfade", None)
            vals.pop("xfade_curve", None)
        return vals
    return heard(a) == heard(b)


def crossfade_curve(vals: Mapping) -> str:
    """🔀 The shape of the crossfade of these play values — equal power where
    they were saved before there was a choice."""
    curve = vals.get("xfade_curve")
    return curve if curve in XFADE_CURVES else XFADE_CURVES[0]


def crossfade_secs(vals: Mapping) -> float:
    """🔀 How long the crossfade of these play values is, 0 = none: switched
    off, or values from before the crossfade that do not have one."""
    if not vals.get("xfade_on", False):
        return 0.0
    try:
        return max(0.0, min(XFADE_MAX_SECS, float(vals.get("xfade", 0) or 0)))
    except (TypeError, ValueError, OverflowError):
        return 0.0


# Bumped when a set's default changes in a way a saved set has to follow.
PLAY_SETS_VERSION = 3
OLD_TOURNAMENT_FADE = 1.5
OLD_TOURNAMENT_SECS = 100


def migrate_play_sets(s: dict) -> dict:
    """Bring play sets saved under older defaults up to date, in place.

    v2 raised the 🏆 tournament fade-out from 1.5 s to 3 s, v3 its play
    length from 1:40 to 1:45. ⚙ Settings saves a set whole, so a stored old
    default is that default as often as a choice — it is lifted; any other
    stored value was chosen and stays. Runs once: an old value picked after
    the update is kept."""
    try:
        version = int(s.get("play_sets_version") or 1)
    except (TypeError, ValueError, OverflowError):
        version = 1
    if version >= PLAY_SETS_VERSION:
        return s
    stored = s.get("tournament_set")
    if isinstance(stored, dict):
        for since, key, old in ((2, "fade", OLD_TOURNAMENT_FADE),
                                (3, "secs", OLD_TOURNAMENT_SECS)):
            with contextlib.suppress(TypeError, ValueError):
                if version < since and float(stored.get(key, 0)) == old:
                    stored[key] = TOURNAMENT_SET[key]
    s["play_sets_version"] = PLAY_SETS_VERSION
    return s


def dance_secs_of(settings: dict) -> dict[str, int]:
    """🏆 The tournament set's own play length per dance — a Viennese Waltz
    cut at 1:30, a Waltz at 1:37 — keyed by dance code, 0 = full.

    A dance not in it runs on the set's one length. Kept beside the set's dict,
    not in it: `apply_play_set` takes that dict as keywords, and a list's own
    values never carry these — they only count while a list stands on the set.
    A hand-edited entry that is not a length is dropped, not guessed at.
    Nothing stored (or no list at all) is the shipped lengths; a list emptied
    in ⚙ Settings stays empty."""
    stored = settings.get(DANCE_SECS_KEY)
    if not isinstance(stored, dict):
        return dict(DANCE_SECS)
    out: dict[str, int] = {}
    for dance, v in stored.items():
        try:
            secs = int(v)
        except (TypeError, ValueError, OverflowError):
            continue
        out[str(dance)] = (0 if secs <= 0
                           else max(LEN_TYPED_MIN, min(LEN_TYPED_MAX, secs)))
    return out


def round_kind(name: str) -> str | None:
    """Which of `ROUND_KINDS` the round `name` is, or None for a round that
    is no tournament round (a party list's 'Standardrunde 1', a dance code).
    Every Zwischenrunde is one kind, and so is a quarter- or eighth-final:
    the per-round lengths are a column per kind, not per numbered round."""
    kind = round_name_kind(name)
    if kind == RoundName.QUARTER:
        return "inter"
    return str(kind) if kind else None


def round_dance_secs_of(settings: dict) -> dict[str, dict[str, int]]:
    """🏆 The per-round overrides of `dance_secs_of`: round kind → dance code
    → seconds, 0 = full. Read like `dance_secs_of`: an entry that is not a
    length, or a round that is not one of `ROUND_KINDS`, is dropped; nothing
    stored is no override at all."""
    stored = settings.get(ROUND_DANCE_SECS_KEY)
    if not isinstance(stored, dict):
        return {}
    out: dict[str, dict[str, int]] = {}
    for kind in ROUND_KINDS:
        # Only a dict: dance_secs_of reads anything else as the shipped lengths.
        if isinstance(stored.get(kind), dict):
            lens = dance_secs_of({DANCE_SECS_KEY: stored[kind]})
            if lens:
                out[kind] = lens
    return out


def round_pd_n_of(settings: dict) -> dict[str, int]:
    """🐂 The Paso Doble's pick per kind of round: round kind → 0 (full) or
    the highlight it stops after. Anything else stored is dropped; a round
    without a pick follows the 🏆 set's highlight stop."""
    stored = settings.get(ROUND_PD_KEY)
    if not isinstance(stored, dict):
        return {}
    out: dict[str, int] = {}
    for kind in ROUND_KINDS:
        try:
            n = int(stored[kind])
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        if n in ROUND_PD_PICKS:
            out[kind] = n
    return out


def tso_of(settings: dict, which: str) -> bool:
    """Where the play set wants the TSO pitch — ⚙ Settings → 🎛 Playsets.

    Read apart from `play_set_of` because the panel's `apply_play_set` has no
    place for it: the toggle lives on the player card.
    """
    stored = settings.get(SET_KEYS[which][0])
    stored = stored if isinstance(stored, dict) else {}
    return bool(stored.get("tso", SET_TSO[which]))


def gemuetlich_of(settings: dict, which: str) -> bool:
    """🛋 Whether the play set holds the dances to their top tempo —
    ⚙ Settings → 🎛 Playsets. Read apart from `play_set_of`, like `tso_of`:
    the toggle lives on the player card."""
    stored = settings.get(SET_KEYS[which][0])
    stored = stored if isinstance(stored, dict) else {}
    return bool(stored.get("gemuetlich", SET_GEMUETLICH[which]))


def gemuetlich_max_of(settings: dict, dance: str) -> float | None:
    """🛋 The top takt `dance` is danced at when gemütlich is on, or None for
    no limit — ⚙ Settings → 🎛 Playsets. A stored 0 is 'no limit', and so is
    anything that is not a positive number."""
    stored = settings.get("gemuetlich_max")
    stored = stored if isinstance(stored, dict) else GEMUETLICH_MAX
    try:
        top = float(stored[dance]) if dance in stored else GEMUETLICH_MAX.get(dance, 0)
    except (TypeError, ValueError, OverflowError):
        return None
    return top if top > 0 else None


def dblclick_ask_of(settings: dict, which: str) -> bool:
    """❓ Whether the set asks before a double-click stops the playing title —
    ⚙ Settings → 🎛 Playsets. Read apart from `play_set_of`, like `tso_of`."""
    stored = settings.get(SET_KEYS[which][0])
    stored = stored if isinstance(stored, dict) else {}
    return bool(stored.get("dblclick_ask", SET_ASK[which]))


def pd_of(settings: dict, which: str = "tournament") -> dict:
    """🐂 The 🏆 tournament / 🎉 party set's Paso Doble: `pd_stop` at a
    highlight, after the `pd_n`th, and `pd_delay` seconds of 'Start after' —
    ⚙ Settings → 🎛 Playsets. Per field, like `play_set_of`: a value of the
    wrong type falls back to the default, one out of range is pulled into the
    panel's."""
    stored = settings.get(SET_KEYS[which][0])
    stored = stored if isinstance(stored, dict) else {}
    out: dict[str, float] = dict(SET_PD[which])
    out["pd_stop"] = bool(stored.get("pd_stop", out["pd_stop"]))
    for k, (lo, hi) in PD_RANGES.items():
        with contextlib.suppress(TypeError, ValueError, OverflowError):
            v = stored.get(k, out[k])
            # 'Start after' runs in half seconds, the pick in whole highlights.
            v = round(float(v) * 2) / 2 if k == "pd_delay" else int(v)
            v = max(lo, min(hi, v))
            out[k] = int(v) if v == int(v) else v
    return out


# Play-length ladder: 15 s rungs up to 2:30, then 0 = "full" (no cut).
LEN_STEP = 15
LEN_MAX = 150
# Typed lengths are NOT held to the ladder — 1:37 is a legitimate answer to
# "how long is this heat". Only the outer bounds still apply: below 5 s the
# fade-out would be longer than the song, and past 20 min no title survives
# anyway, so anything longer is what "full" is for.
LEN_TYPED_MIN = 5
LEN_TYPED_MAX = 20 * 60


def _ascii_digits(text: str) -> bool:
    """`isdigit()` is also true for "²", which `int()` then refuses."""
    return text.isascii() and text.isdigit()


def parse_play_length(text: str) -> int | None:
    """Seconds out of a typed play length, or None if it is not one.

    Takes "1:37", "97", "2:00" and — because that is what the label itself
    shows in the off position — "full" (in the app's language too), which is 0.
    Returns None rather than guessing at anything else, so a slip leaves the
    length untouched."""
    text = (text or "").strip().lower()
    if not text:
        return None
    if text in ("full", "komplett", "voll", i18n.t("full").lower()):
        return 0
    if ":" in text:
        mins, _, secs = text.partition(":")
        if not _ascii_digits(mins.strip()) or not _ascii_digits(secs.strip()):
            return None
        total = int(mins) * 60 + int(secs)
    elif _ascii_digits(text):
        total = int(text)
    else:
        return None
    return max(LEN_TYPED_MIN, min(LEN_TYPED_MAX, total)) if total else 0
