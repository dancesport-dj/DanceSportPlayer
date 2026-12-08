"""🏆 The tournament pane's file: the tree the operator filed, the view it was
left in, and the 🔄 merge of a linked folder's fresh walk.

Split off gui.tournament_tree; the pane reads and writes through these, and
nothing here knows a widget.
"""
import os
from pathlib import Path

from planner.playlist.planned import path_key

# The two ways to look at a filed weekend. Slots is what the pane opens in: on
# the desk a tournament is something you grab, not something you read.
VIEW_SLOTS = "slots"   # ▦ folders left, their playlists as draggable tiles
VIEW_LIST = "list"     # ▤ the whole tree left, the picked playlist's tracks right


def normalize_nodes(data) -> list[dict]:
    """Whatever is in the JSON → the node list this pane works on.

    Hand-editing the file is expected (it is a plain list of names and paths),
    so anything unreadable is dropped rather than raised: a typo in one branch
    must not cost the operator the whole weekend's tree.
    """
    out: list[dict] = []
    for raw in data if isinstance(data, list) else []:
        if not isinstance(raw, dict):
            continue
        name = str(raw.get("name") or "").strip()
        if not name:
            continue
        if raw.get("m3u"):
            out.append({"name": name, "m3u": str(raw["m3u"])})
        else:
            node = {"name": name,
                    "children": normalize_nodes(raw.get("children"))}
            if raw.get("source"):   # 🔗 the disk folder it was added from
                node["source"] = str(raw["source"])
            out.append(node)
    return out


def load_tree(store) -> list[dict]:
    """The saved tree, or [] when there is none yet (the normal first start)."""
    data = store.read()
    return normalize_nodes(data.get("tournaments")
                           if isinstance(data, dict) else data)


def _leaf_keys(nodes: list[dict]) -> set[str]:
    keys: set[str] = set()
    for n in nodes:
        if n.get("m3u"):
            keys.add(path_key(n["m3u"]))
        else:
            keys |= _leaf_keys(n.get("children") or [])
    return keys


def merge_linked(old: list[dict], fresh: list[dict], src: Path) -> list[dict]:
    """🔄 A linked branch's children after a refresh: `old` as the operator
    left it, minus the playlists under `src` that are gone from the disk, plus
    the ones that came, filed by the disk's folders (into a folder of that
    name where the branch still has one). A playlist missing from the fresh
    walk but still on disk stays — its folder may just not have been readable."""
    fresh_keys, old_keys = _leaf_keys(fresh), _leaf_keys(old)
    under = path_key(src).rstrip("\\/") + os.sep

    def gone(leaf: dict) -> bool:
        key = path_key(leaf["m3u"])
        return (key.startswith(under) and key not in fresh_keys
                and not os.path.isfile(leaf["m3u"]))

    def prune(nodes: list[dict]) -> list[dict]:
        kept = []
        for n in nodes:
            if n.get("m3u"):
                if not gone(n):
                    kept.append(n)
                continue
            was_empty = not n.get("children")
            n["children"] = prune(n.get("children") or [])
            if n["children"] or was_empty:
                kept.append(n)
        return kept

    def only_new(folder: dict) -> dict | None:
        children = []
        for c in folder.get("children") or []:
            if c.get("m3u"):
                if path_key(c["m3u"]) not in old_keys:
                    children.append(c)
            elif (sub := only_new(c)) is not None:
                children.append(sub)
        return {"name": folder["name"], "children": children} if children else None

    def graft(level: list[dict], fresh_level: list[dict]):
        for f in fresh_level:
            if f.get("m3u"):
                if path_key(f["m3u"]) not in old_keys:
                    level.append(f)
                continue
            name = str(f.get("name", "")).casefold()
            match = next((n for n in level if not n.get("m3u")
                          and str(n.get("name", "")).casefold() == name), None)
            if match is not None:
                graft(match.setdefault("children", []), f.get("children") or [])
            elif (new := only_new(f)) is not None:
                level.append(new)

    merged = prune(old)
    graft(merged, fresh)
    return merged


def load_view(store) -> str:
    """Which of the two views the pane was left in — the slot board unless the
    file says otherwise, which is also what a tree filed before either of them
    existed gets."""
    data = store.read()
    view = data.get("view") if isinstance(data, dict) else None
    return VIEW_LIST if view == VIEW_LIST else VIEW_SLOTS


def save_tree(store, nodes: list[dict], view: str = VIEW_SLOTS,
              columns: dict | None = None) -> bool:
    """False when the file did not land (the store has logged why)."""
    data = {"version": 1, "tournaments": nodes,
            "view": VIEW_LIST if view == VIEW_LIST else VIEW_SLOTS}
    if columns is not None:
        data["columns"] = columns
    return store.write(data)
