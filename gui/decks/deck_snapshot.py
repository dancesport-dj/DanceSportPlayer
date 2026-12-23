"""💾 A deck's saved form — what autosave, undo and export store for it.

Split off the persistence mixin: turning a deck into its JSON-able snapshot, and
a snapshot's rounds back into a playlist grid, needs the table's rows and a way
to resolve a path — not the window. So both are plain functions here, tested
without one; the window binds its deck context and its library to them.
"""
from planner.music.path_text import file_name

# More heats than any round is ever drawn into (the dialogs offer 20). An
# autosave that says more without the titles to fill them is broken or crafted:
# 2e6 built as many empty rows.
MAX_HEATS = 100


def _heat_count(r: dict, grid: dict) -> int:
    """The round's saved heat count, 1..MAX_HEATS, or up to as many as
    the grid really holds (a dropped folder makes a heat per title); the grid's
    own size when the number is not one."""
    try:
        heats = int(r.get("heats", 1))
    except (TypeError, ValueError, OverflowError):
        heats = len(grid)
    return max(1, min(heats, max(MAX_HEATS, len(grid))))


def grid_columns(rounds_data: list, n_dances: int) -> dict[int, int]:
    """Saved grid column -> dance index. The identity, except for a grid saved
    with gaps: before the fix for review B0 a static deck whose dance was
    hidden in every round stored `dances` compacted but the grid under the raw
    column numbers (4 dances, keys 0, 2, 3, 4). Its used columns, in order, are
    exactly the compacted dances, so they move up instead of the last one
    being dropped."""
    used: set[int] = set()
    for r in rounds_data:
        for hcol in (r.get("grid") or {}).values():
            for key in hcol:
                try:
                    used.add(int(key))
                except (TypeError, ValueError):
                    continue
    if not used or max(used) < n_dances or len(used) > n_dances:
        return {d: d for d in range(n_dances)}
    return {col: d for d, col in enumerate(sorted(used))}


def _rekeyed(rounds_data: list, columns: dict[int, int]) -> list[dict]:
    """Copies of the rounds with each grid key moved by `columns` (saved
    column -> new one); a key not in it is left out."""
    def rekey(hcol: dict) -> dict:
        out = {}
        for key, path in hcol.items():
            try:
                col = int(key)
            except (TypeError, ValueError):
                continue
            if col in columns:
                out[str(columns[col])] = path
        return out
    return [{**r, "grid": {h: rekey(hcol) for h, hcol in (r.get("grid") or {}).items()}}
            for r in rounds_data]


def renumbered_rounds(rounds_data: list, n_dances: int) -> list[dict]:
    """The rounds with their grid keyed by dance index (see `grid_columns`),
    for the readers that index the grid themselves: split_day_rounds."""
    return _rekeyed(rounds_data, grid_columns(rounds_data, n_dances))


def without_hidden_dances(rounds_data: list, dances: list[str]
                          ) -> tuple[list[dict], list[str]]:
    """The rounds and dances an export writes: a dance hidden in every round
    (in each one's skip_dances) has no title anywhere, and is left out
    instead of written as one "(no song found)" per heat. The grid must be
    keyed by dance index (`renumbered_rounds`)."""
    if not rounds_data:
        return rounds_data, dances
    absent = set.intersection(*(set(r.get("skip_dances") or []) for r in rounds_data))
    if not absent:
        return rounds_data, dances
    kept = [d for d in dances if d not in absent]
    columns = {i: kept.index(d) for i, d in enumerate(dances) if d not in absent}
    return _rekeyed(rounds_data, columns), kept


def playlist_from_grid(rounds_data: list, n_dances: int, resolve,
                       progress_cb=None) -> dict:
    """Rebuild a {round_name: [[entry|None per dance] per heat]} dict from a
    serialized grid, `resolve(path)` turning each saved path into an entry.

    `progress_cb(done, total, name)` is for the callers that make the user
    wait: a path the library doesn't know has its tags read off the disk
    (~50 ms each), so a long imported list spends its whole save in here."""
    total = sum(1 for r in rounds_data
                for hcol in (r.get("grid") or {}).values()
                for p in hcol.values() if p)
    done = 0
    columns = grid_columns(rounds_data, n_dances)
    playlist: dict = {}
    for r in rounds_data:
        grid = r.get("grid", {})
        heats = _heat_count(r, grid)
        heat_list = []
        for h in range(heats):
            hcol = grid.get(str(h), {})
            row = [None] * n_dances
            for col, d in columns.items():
                p = hcol.get(str(col))
                if p:
                    row[d] = resolve(p)
                    done += 1
                    if progress_cb:
                        progress_cb(done, total, file_name(str(p)))
            heat_list.append(row)
        playlist[r["name"]] = heat_list
    return playlist


def _serialize_player_list(table, metas, meta_ctx: dict) -> dict | None:
    """A free running order's snapshot, stored as a flat theme list."""
    entries = [m.entry for m in metas if m.entry is not None]
    if not entries:
        return None
    # Serialized as a theme, because in the file a running order IS a flat
    # list of tracks — export, undo diffing and the row flash then work
    # unchanged. The flag is what tells the restore to bring it back as a
    # player list rather than as a themed deck; the sections carry the
    # rounds its ─── strips are headed with (derived once, at load).
    paths = {str(e.path) for e in entries}
    sections = getattr(table, "player_sections", None) or {}
    state = {
        "mode": "Theme",
        "player_list": True,
        "style": meta_ctx["style"],
        "dance_class": meta_ctx["dance_class"],
        "age": meta_ctx["age"],
        "theme_label": getattr(table, "warmup_label", "") or "",
        "theme_entries": [str(e.path) for e in entries],
        "player_sections": {p: n for p, n in sections.items() if p in paths},
    }
    # 🔁 marks, same rule as the grid below: a free running order may
    # carry them too, and losing them at the next start would make the
    # mark useless exactly where the evening is longest.
    marked = sorted(table.marked_paths & paths)
    if marked:
        state["marked"] = marked
    return state


def _serialize_rounds(table, song_metas, backup_metas) -> list[dict]:
    """The grid's rounds in first-seen order, each with its config,
    per-heat grid of paths, final-round backups and hidden dances."""
    # Rounds in first-seen order; each carries its config + per-heat grid of paths.
    rounds: list[dict] = []
    seen: dict[str, dict] = {}
    for m in song_metas:
        rn = m.round_name
        r = seen.get(rn)
        if r is None:
            r = {
                "name": rn,
                "tier": m.tier,
                "prefer_fresh": bool(m.prefer_fresh),
                "strategy": m.strategy,
                "heats": 0,
                "grid": {},   # "h_idx" → {"d_idx" → path | null}
            }
            # Stacked 📅 day-plan deck: which competition this round belongs to.
            ctx = getattr(table, "round_ctx", {}).get(rn)
            if ctx:
                r["ctx"] = dict(ctx)
            seen[rn] = r
            rounds.append(r)
        h, d = m.h_idx, m.d_idx
        r["heats"] = max(r["heats"], h + 1)
        e = m.entry
        r["grid"].setdefault(str(h), {})[str(d)] = str(e.path) if e else None

    # Final-round backups (stacked under a slot) → per-round "backups" map.
    for m in backup_metas:
        r = seen.get(m.round_name)
        if r is None:
            continue
        key = f"{m.h_idx}/{m.d_idx}"
        r.setdefault("backups", {}).setdefault(key, []).append(str(m.entry.path))

    # Per-round hidden dances (🗑 "remove dance from this round") → "skip_dances".
    for rn, skipped in getattr(table, "round_skip_dances", {}).items():
        r = seen.get(rn)
        if r is not None and skipped:
            r["skip_dances"] = sorted(skipped)
    return rounds


def static_dances(loaded_dances, song_metas) -> list[str]:
    """A static deck's dance columns, indexed by the rows' d_idx: the list it
    was loaded with when the rows agree with it, else recovered from the rows."""
    loaded = list(loaded_dances or [])
    if all(m.d_idx < len(loaded) and loaded[m.d_idx] == m.dance for m in song_metas):
        return loaded
    dance_by_idx: dict[int, str] = {}
    for m in song_metas:
        dance_by_idx[m.d_idx] = m.dance
    return [dance_by_idx[i] for i in sorted(dance_by_idx)]


def serialize_deck(table, meta_ctx: dict) -> dict | None:
    """Snapshot a deck's working grid (exactly as shown, incl. ↺ / moves / drops)
    into a JSON-able dict, or None when there's nothing worth saving.

    `meta_ctx` is the deck's generation context (mode/style/class/age/theme)."""
    metas = [m for m in table.row_meta if m]
    if getattr(table, "player_list", False):
        return _serialize_player_list(table, metas, meta_ctx)
    if meta_ctx["mode"] == "Theme" and not table.dynamic:
        entries = [m.entry for m in metas
                   if m.theme and m.entry is not None]
        if not entries:
            return None
        return {
            "mode": "Theme",
            "style": meta_ctx["style"],
            "dance_class": meta_ctx["dance_class"],
            "age": meta_ctx["age"],
            "theme_label": meta_ctx["theme_label"],
            "theme_entries": [str(e.path) for e in entries],
        }

    song_metas = [m for m in metas if not m.theme
                  and m.round_name is not None and not m.backup]
    backup_metas = [m for m in metas if m.backup
                    and m.entry is not None]
    if not song_metas:
        return None

    # Dance column order — for dynamic decks it's the live column list (so empty
    # columns survive); a static deck's is the list it was loaded with, which
    # the rows' d_idx index into. A dance hidden in every round has no rows,
    # and a list rebuilt from the rows alone shifted every column after it
    # (review B0).
    if table.dynamic and table.dynamic_dances:
        dances = list(table.dynamic_dances)
    else:
        dances = static_dances(getattr(table, "loaded_dances", None), song_metas)

    rounds = _serialize_rounds(table, song_metas, backup_metas)

    state = {
        "mode": "Favorites",
        "ui_mode": meta_ctx.get("ui_mode", "Favorites"),
        "style": meta_ctx["style"],
        "dance_class": meta_ctx["dance_class"],
        "age": meta_ctx["age"],
        "use_timbre": bool(table.use_timbre),
        "dances": dances,
        "rounds": rounds,
        "dynamic": bool(table.dynamic),
        "dynamic_capacity": list(table.dynamic_capacity),
    }
    # 🎲 The seed the deck was generated from: the same seed and settings deal
    # the same playlist again, which makes a surprising pick traceable.
    suggester = getattr(table, "suggester", None)
    if suggester is not None:
        state["seed"] = suggester.seed

    # 🔁 "potential replace" marks (Ctrl+M) — only the ones whose song is still
    # in this deck, so marks left behind by re-rolled/removed tracks don't pile
    # up in the state file.
    live_paths = {str(m.entry.path) for m in metas
                  if m.entry is not None and getattr(m.entry, "path", None)}
    marked = sorted(table.marked_paths & live_paths)
    if marked:
        state["marked"] = marked
    # 📌 pins, by the same rule.
    pinned = sorted(table.pinned_paths & live_paths)
    if pinned:
        state["pinned"] = pinned
    return state
