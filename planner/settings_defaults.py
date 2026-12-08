"""⚙ The default of every setting that has one fixed default.

gui_settings.json keeps only what the person changed (plus what
gui.dialogs.load_settings fills in at start), so a reader asks for a value
with its default. The default lives here once, not at each reader: the desk,
the player and their settings dialogs read the same keys and had them
spelled twice (`10` beside player.audio.mix's CART_DUCK_PCT).

A setting whose absence means something (a folder not yet chosen, a column
layout not yet dragged), or whose default is computed (a port, a class
constant), is not in here; its reader keeps `.get`. tests/app/test_settings_defaults.py
keeps every literal key read through `setting` in this table.
"""

DEFAULTS = {
    "ai_brief": "",
    "ai_event_ai_check": True,
    "ai_event_new_share": 20,
    "ai_event_rare_share": 15,
    "ai_event_schedule": "",
    "ai_event_series": "",
    "ai_event_use_class": True,
    "ai_event_use_event": True,
    "ai_flat_count": 60,
    "ai_wishes": "",
    "announce_heat": False,
    "announce_heat_only": False,
    "announce_lead": False,
    "announce_next": False,
    "announce_voice": "random",
    "announce_wait": False,
    "auto_advance": True,
    "cart_bg_pd_quiet": True,
    "cart_duck_pct": 10,
    "cart_pad_duck_pct": 10,
    "cartwall_pane": False,
    "notepad_pane": False,
    "celebrate_mode": "off",
    "check_tempo_dev_pct": 10,
    "clock_time_only": False,
    "closing_song": "",
    "dblclick_plays": False,
    "desk_fade_ms": 300,
    "duck_pct": 10,
    "fade_in_secs": 0,
    "fade_inside": True,
    "fade_secs": 3,
    "guest_qr_presenter": True,
    "hand_fade_secs": 0,
    "hard_end_fade_secs": 3.0,
    "keep_awake": True,
    "library_pane": True,
    "loudness_eq": True,
    "master_volume": 0.9,
    "mute_system_sounds": True,
    "open_dir": "",
    "pause_enabled": False,
    "pause_secs": 15,
    "pd_highlight_n": 2,
    "pd_highlight_stop": True,
    "pd_start_delay": 0,
    "play_secs": 105,
    "pre_roll_secs": 0,
    "presenter_controls": False,
    "presenter_last_played": False,
    "presenter_screen": 0,
    "presenter_screen_name": "",
    "presenter_theme": "default",
    "preview_player": True,
    "release_audio_idle": False,
    "remember_pos": False,
    "repeat_list": False,
    "resume_fade_secs": 2.0,
    "show_artwork": True,
    "show_waveform": True,
    "single_set_button": True,
    "sound_advanced_open": False,
    "stop_at_mode": "end",
    "tempo_reset_per_track": True,
    "timed_enabled": True,
    "tso_equalize": True,
    "vol_buttons": True,
    "xfade_curve": "equal",
}


def setting(settings: dict, key: str):
    """The stored value, or the default above; a key not in DEFAULTS raises
    KeyError, so a misspelt name fails where it is read."""
    return settings.get(key, DEFAULTS[key])


CLOCK_MODES = ("date", "time", "off")


def clock_mode(settings: dict) -> str:
    """⛶ What the fullscreen clock shows: "date" (date and time), "time" or
    "off". Before the choice had three answers it was a tick for "only the
    time", and a stored tick still means that."""
    mode = settings.get("fullscreen_clock")
    if mode in CLOCK_MODES:
        return mode
    return "time" if setting(settings, "clock_time_only") else "date"
