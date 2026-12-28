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
    # Longest a cut should run (4:00): past it it drags and wastes floor time,
    # as the Java checkIfLongLength had it.
    "check_max_play_secs": 240,
    # Shortest cut that still covers the 1:30–1:45 TSO play time (1:45): at or
    # below it the song would fade out or loop mid-heat.
    "check_min_play_secs": 105,
    # Loudest noise floor before a track counts as hissy: over 150 library
    # tracks the median is −78 dB and only ~3 % stay above −50 dB.
    "check_noise_floor_db": -50,
    "check_tempo_dev_pct": 10,
    "clock_time_only": False,
    "closing_song": "",
    "dblclick_action": "nothing",
    "dblclick_plays": False,
    "desk_fade_ms": 300,
    "duck_down_ms": 2000,
    "duck_pct": 10,
    "duck_up_ms": 2000,
    "error_reports": False,
    "exclude_no_class": False,
    "fade_in_secs": 0,
    "fade_inside": True,
    "fade_secs": 3,
    "german_dance_terms": False,
    "global_search": False,
    "guest_auto_queue": False,
    "guest_qr_presenter": True,
    "hand_fade_secs": 0,
    "hard_end_fade_secs": 3.0,
    "keep_awake": True,
    "library_pane": True,
    "m3u_format": "utf-8",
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
    "presenter_picture": "",   # 🖼 the kept copy behind the picture theme
    "presenter_picture_style": {},   # 🤖 the AI's colours and font for it
    "presenter_theme": "default",
    "preview_player": True,
    "release_audio_idle": False,
    "remember_pos": False,
    "remove_played": False,
    "repeat_list": True,
    "resume_fade_secs": 2.0,
    "show_artwork": True,
    "show_waveform": True,
    "single_set_button": True,
    "sound_advanced_open": False,
    "stop_at_mode": "end",
    "tempo_reset_per_track": True,
    "time_format": "hours",
    "timed_enabled": True,
    "tso_equalize": True,
    "update_check": False,
    "vol_buttons": True,
    "waveform_kind": "average",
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
