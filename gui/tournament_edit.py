"""🏆 Editing the tournament tree: folders added, linked to a disk folder and
refreshed, playlists filed by drop or by picker, renamed, moved and removed,
and the right-click menu that offers all of it.

Split off gui.tournament_tree as a mixin of TournamentTree.
"""
import logging
import os
import threading
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import QEventLoop, QModelIndex, QTimer
from PySide6.QtWidgets import QInputDialog, QMenu, QTreeWidgetItemIterator

from gui.common import BusyDialog
from gui.tournament_store import VIEW_SLOTS, merge_linked
from gui.tournament_tiles import ROLE_KEY, TourneyTree
from planner import i18n
from planner.playlist.planned import path_key
from planner.playlist.playlist_text import PLAYLIST_SUFFIXES
from shared import ask

if TYPE_CHECKING:
    from gui.window.hosts import TournamentTreeHost
else:
    TournamentTreeHost = object

log = logging.getLogger("dancesport.gui.tournament_tree")


class TournamentEditMixin(TournamentTreeHost):
    """Everything that changes the filed tree."""

    # ── Editing the tree ──

    def _target_children(self) -> list[dict]:
        """Where a new entry goes: into the selected folder, beside a selected
        playlist, at the root when nothing is selected."""
        key = self._current_key()
        while key:
            node = self._node_at(key)
            if node is not None and not node.get("m3u"):
                return node.setdefault("children", [])
            key = key.rpartition("/")[0]
        return self.nodes

    def _add_folder(self):
        name, ok = QInputDialog.getText(self, "New folder",
                                        "Name (competition, day, tournament):")
        name = (name or "").strip()
        if not ok or not name:
            return
        children = self._target_children()
        if self._folder_name_taken(children, name):
            self._warn_folder_taken(name)
            return
        new = {"name": name, "children": []}
        children.append(new)
        self._save()
        self._rebuild()
        self._pick_node(new)

    @staticmethod
    def _folder_name_taken(siblings: list[dict], name: str, skip: dict | None = None) -> bool:
        """A folder of that name (case aside) already on this level. Playlists
        do not count, and `skip` is the folder being renamed."""
        wanted = name.casefold()
        return any(n is not skip and not n.get("m3u")
                   and str(n.get("name", "")).casefold() == wanted for n in siblings)

    def _warn_folder_taken(self, name: str):
        ask.inform(
            self, "Folder name",
            i18n.t("There is already a folder “%s” on this level.") % name)

    def _refresh_linked(self, node: dict):
        """🔄 A 🔗 folder read from its disk folder again: playlists that came
        are filed, ones that went are dropped. Everything the operator did to
        the branch stays — names, folders of their own, playlists moved or
        filed in by hand (`_merge_linked`)."""
        src = Path(node.get("source") or "")
        read = self._read_folders([src]) if src.is_dir() else {src: None}
        if src not in read:   # the walk failed and has said why
            return
        fresh = read[src]
        if fresh is None:
            ask.inform(
                self, "Add folder", i18n.t("No .m3u playlists found under “%s”.") % src.name)
            return
        node["children"] = merge_linked(node.get("children") or [],
                                         fresh["children"], src)
        self._save()
        self._rebuild()
        log.info("🏆 Refreshed a linked folder\n"
                 "folder: %s\n"
                 "playlists: %s", src, self._leaf_count([node]))

    def _add_playlists(self):
        files = ask.open_files(
            self, "Add playlists to the tournament tree", "",
            "Playlists (*.m3u);;All files (*)")
        if files:
            self._add_m3u_files(self._target_children(),
                                [Path(f) for f in files])

    def _add_playlist_folder(self):
        """A whole folder off the disk, filed as a dropped one would be: a
        branch mirroring it, with every .m3u under it."""
        folder = ask.pick_folder(
            self, "Add a folder of playlists to the tournament tree")
        if folder:
            self._add_m3u_files(self._target_children(), [Path(folder)])

    def _on_files_dropped(self, item, paths):
        """.m3u files and folders dragged in from Explorer — they land in the
        folder they were dropped on (or beside the playlist they were dropped
        on). A folder arrives as a branch mirroring what is inside it."""
        self.tree.setCurrentItem(item)
        self._add_m3u_files(self._target_children(), paths)

    def _siblings_of(self, target: dict, nodes=None) -> list[dict] | None:
        """The list `target` is an entry of (by identity), None when not filed."""
        nodes = self.nodes if nodes is None else nodes
        if any(n is target for n in nodes):
            return nodes
        for n in nodes:
            found = self._siblings_of(target, n.get("children") or [])
            if found is not None:
                return found
        return None

    def _on_nodes_moved(self, nodes: list[dict], target: dict | None, where: str):
        """🏆 Rows dragged within the tree: into a folder (`into`, or `first`
        for the line under an open folder), beside a row (`before` / `after`) or
        to the end of the top level (`end`)."""
        if not nodes or (target is not None
                         and any(TourneyTree.contains(n, target) for n in nodes)):
            return
        siblings = (self._siblings_of(target)
                    if target is not None and where in ("before", "after") else None)
        if where in ("before", "after") and siblings is None:
            return
        for node in nodes:
            self._remove_from(self.nodes, node)
        if where == "into" and target is not None:
            target.setdefault("children", []).extend(nodes)
        elif where == "first" and target is not None:
            target.setdefault("children", [])[0:0] = nodes
        elif siblings is not None:
            at = next(i for i, n in enumerate(siblings) if n is target)
            at += 1 if where == "after" else 0
            siblings[at:at] = nodes
        else:
            self.nodes.extend(nodes)
        log.info("🏆 Moved within the tree\n"
                 "entries: %s\n"
                 "to: %s (%s)", len(nodes), (target or {}).get("name", "top level"), where)
        self._save()
        self._rebuild()
        self._pick_node(nodes[0])

    def _folder_node(self, folder: Path, tick=None, walked=None) -> dict | None:
        """A dropped folder as a branch: sub-folders become folders, .m3u files
        become playlists — folders first, then files, as Explorer shows them.
        None when there is no playlist under it at all — a music folder would
        otherwise arrive as an empty skeleton.

        `tick(folder)` is called for every folder read, so the walk can say
        where it is instead of looking hung.

        `walked` holds where junctions and directory symlinks led so far:
        `is_dir()` follows either, and a link back to a parent would be read
        until Python gave up."""
        if tick is not None:
            tick(folder)
        if walked is None:
            walked = {os.path.normcase(os.path.realpath(folder))}
        children: list[dict] = []
        try:
            items = sorted(folder.iterdir(),
                           key=lambda p: (p.is_file(), p.name.lower()))
        except OSError as exc:
            log.warning("🏆 Could not read the dropped folder\n"
                        "folder: %s\n"
                        "error: %s", folder, exc)
            return None
        for p in items:
            if p.is_dir():
                if p.is_junction() or p.is_symlink():
                    real = os.path.normcase(os.path.realpath(p))
                    if real in walked:
                        continue
                    walked.add(real)
                sub = self._folder_node(p, tick, walked)
                if sub is not None:
                    children.append(sub)
            elif p.name.lower().endswith(PLAYLIST_SUFFIXES):
                children.append({"name": p.stem, "m3u": str(p)})
        return {"name": folder.name, "children": children} if children else None

    def _read_folders(self, folders: list[Path]) -> dict[Path, dict | None]:
        """Each folder's branch (`_folder_node`), read on a worker thread.

        A weekend on a network or Dropbox drive is thousands of directories, and
        a single listing there can take seconds. Walked on the UI thread, the
        wait dialog could not paint or pulse, and Windows drew its frozen
        copy over the window. With the event loop running, the dialog can wait
        the usual grace period: a folder of a few playlists shows none.

        A folder whose walk raised is left out of the answer and named in an
        error box; read as None it said "No .m3u playlists found"."""
        branches: dict[Path, dict | None] = {}
        failed: dict[Path, Exception] = {}
        seen = [0, ""]

        def tick(folder: Path):
            seen[0] += 1
            seen[1] = folder.name

        def walk():
            for folder in folders:
                try:
                    branches[folder] = self._folder_node(folder, tick)
                except Exception as exc:
                    log.exception("🏆 Reading a dropped folder failed\n"
                                  "folder: %s", folder)
                    failed[folder] = exc

        worker = threading.Thread(target=walk, name="tree-folder-walk", daemon=True)
        dlg = BusyDialog(self, message="📁 Reading the dropped folder…")
        dlg.set_progress(0, 0)   # its final shape before it is ever shown
        loop = QEventLoop()
        poll = QTimer()
        poll.setInterval(50)

        def check():
            if seen[0]:
                dlg.set_progress(0, 0, f"{seen[0]} folder(s) read  ·  {seen[1]}")
            if not worker.is_alive():
                loop.quit()

        poll.timeout.connect(check)
        worker.start()
        dlg.show_after()
        poll.start()
        loop.exec()
        poll.stop()
        dlg.finish()   # before any message box, or it sits behind it
        for folder, exc in failed.items():
            ask.error(self, "Add folder",
                      i18n.t("Couldn't read the folder “%s”:\n%s") % (folder.name, exc))
        return branches

    def _folders_in_tree(self) -> list[dict]:
        """Every folder node in the tree right now, at any depth."""
        found, stack = [], [self.nodes]
        while stack:
            for n in stack.pop():
                if isinstance(n.get("children"), list):
                    found.append(n)
                    stack.append(n["children"])
        return found

    def _target_after_walk(self, target: dict | None) -> list[dict]:
        """The list to file into once the walk is over. A 🔗 refresh during
        the walk gives a folder a new children list, so the folder is looked
        up by its node. Removed meanwhile, filed into it the playlists would
        have gone with it: the root keeps them."""
        if target is not None and any(n is target for n in self._folders_in_tree()):
            return target["children"]
        return self.nodes

    def _add_m3u_files(self, children: list[dict], paths: list[Path]):
        target = next((n for n in self._folders_in_tree() if n["children"] is children), None)
        folders = [p for p in paths if p.is_dir()]
        branches = self._read_folders(folders) if folders else {}
        children = self._target_after_walk(target)
        added = 0
        empty: list[str] = []
        filed: list[dict] = []
        for p in paths:
            if p in folders:
                if p not in branches:   # the walk failed and has said why
                    continue
                node = branches[p]
                if node is None:
                    empty.append(p.name)
                    continue
                node["source"] = str(p)
                children.append(node)
                filed.append(node)
                added += self._leaf_count([node])
            else:
                leaf = {"name": p.stem, "m3u": str(p)}
                children.append(leaf)
                filed.append(leaf)
                added += 1
        for name in empty:
            ask.inform(
                self, "Add folder", i18n.t("No .m3u playlists found under “%s”.") % name)
        if not added:
            return
        self._save()
        self._rebuild()
        self._pick_node(filed[0])
        log.info("🏆 Added %s playlist(s) to the tournament tree", added)

    def file_saved(self, paths: list[Path], folder: str | None = None) -> int:
        """Just-saved .m3u files, filed where "Add playlists…" would put them —
        a tournament day in a folder `folder` there, the one of that name
        when it already exists. A file filed there already is not filed
        again, so saving a day twice leaves one entry each. The day's folder,
        or the first playlist, is then picked. Returns how many were filed."""
        children = self._target_children()
        day = None
        if folder:
            # Picked (after the last save of it) is the day's folder itself.
            key = self._current_key()
            while key and day is None:
                node = self._node_at(key)
                if node is not None and not node.get("m3u") and node.get("name") == folder:
                    day = node
                key = key.rpartition("/")[0]
            day = day or next((n for n in children
                               if not n.get("m3u") and n.get("name") == folder), None)
            if day is None:
                day = {"name": folder, "children": []}
                children.append(day)
            children = day.setdefault("children", [])
        there = {path_key(n["m3u"]) for n in children if n.get("m3u")}
        added = 0
        for p in paths:
            if path_key(p) not in there:
                there.add(path_key(p))
                children.append({"name": Path(p).stem, "m3u": str(p)})
                added += 1
        if added:
            self._save()
            self._rebuild()
        first = next((n for n in children if n.get("m3u")
                      and paths and path_key(n["m3u"]) == path_key(paths[0])), None)
        shown = day if day is not None else first
        if shown is not None:
            self._pick_node(shown)
        return added

    def _key_of(self, target: dict, nodes=None, prefix: str = "") -> str | None:
        """The index path of node `target` (by identity), None when not filed."""
        for i, node in enumerate(self.nodes if nodes is None else nodes):
            key = f"{prefix}{i}"
            if node is target:
                return key
            found = self._key_of(target, node.get("children") or [], key + "/")
            if found is not None:
                return found
        return None

    def _pick_node(self, node: dict):
        """Pick `node` in the tree — a playlist in the ▦ view on its folder's
        board, since it is no tree row there — and scroll it into view."""
        key = self._key_of(node)
        if key is None:
            return
        self._open_way_to(key)
        if node.get("m3u") and self.view == VIEW_SLOTS:
            self._select_key(key.rpartition("/")[0])
            self.board.select(key)
        else:
            self._select_key(key)
        item = self.tree.currentItem()
        if item is not None:
            self.tree.scrollToItem(item)
        # A dialog just closed: the keys must land on the tree, not wherever the
        # dialog's parent had them.
        self.tree.setFocus()

    def _open_way_to(self, key: str):
        """Unfold every folder above `key`, so what is picked is not hidden
        behind a fold the operator left shut."""
        parts = key.split("/")[:-1]
        wanted = {"/".join(parts[:i]) for i in range(1, len(parts) + 1)}
        it = QTreeWidgetItemIterator(self.tree)
        while it.value():
            item = it.value()
            if item.data(0, ROLE_KEY) in wanted:
                item.setExpanded(True)
            it += 1

    def _on_tree_double_click(self, item, _col: int):
        """Double-click on a playlist loads it — MainWindow asks first when the
        deck it would land on is not empty. A folder just folds open/shut."""
        node = self._node_at(item.data(0, ROLE_KEY)) if item else None
        m3u = (node or {}).get("m3u")
        if not m3u:
            return
        if not Path(m3u).is_file():
            ask.warn(self, "Load playlist",
                     i18n.t("The playlist file is gone:\n\n%s") % m3u)
            return
        self.loadRequested.emit(str(m3u))

    def _rename(self):
        # No argument of its own: this is a button slot, and Qt hands a slot
        # that accepts one the `checked` flag — which would arrive as the node.
        nodes = self._picked_nodes()
        if len(nodes) == 1:
            self._rename_node(nodes[0])

    def _rename_node(self, node: dict | None):
        if node is None:
            return
        name, ok = QInputDialog.getText(self, "Rename", "Name:",
                                        text=node["name"])
        name = (name or "").strip()
        if ok and name:
            siblings = self._siblings_of(node)
            if (not node.get("m3u") and siblings is not None
                    and self._folder_name_taken(siblings, name, skip=node)):
                self._warn_folder_taken(name)
                return
            node["name"] = name
            self._save()
            self._rebuild()

    def _remove_from(self, nodes: list[dict], node: dict) -> bool:
        for i, n in enumerate(nodes):
            if n is node:
                del nodes[i]
                return True
            if n.get("children") and self._remove_from(n["children"], node):
                return True
        return False

    def _remove(self):
        nodes = self._picked_nodes()
        if len(nodes) == 1:
            self._remove_node(nodes[0])
            return
        if not nodes or not ask.confirm(self, "Remove",
                i18n.t("Remove %d entries from the tree?\n\n%d playlist file(s) are listed "
                       "under them — they stay on disk, only these entries go.")
                % (len(nodes), self._leaf_count(nodes)), default=False):
            return
        for node in nodes:
            self._remove_from(self.nodes, node)
        self._save()
        self._rebuild()

    def _remove_node(self, node: dict | None):
        if node is None:
            return
        held = self._leaf_count([node])
        if held and not ask.confirm(self, "Remove",
                i18n.t("Remove “%s” from the tree?\n\n%d playlist file(s) are listed under "
                       "it — they stay on disk, only this entry goes.") % (node['name'], held), default=False):
            return
        if self._remove_from(self.nodes, node):
            self._save()
            self._rebuild()

    def _on_context_menu(self, pos):
        item = self.tree.itemAt(pos)
        if item is not None:
            # The row right-clicked is what it acts on — all the marked ones
            # when it is among them.
            if not item.isSelected():
                self.tree.setCurrentItem(item)
            self.board.select("")
        else:
            # The white space acts on the top of the tree: a folder left
            # selected behind collapsed rows would otherwise take the new entry.
            self.tree.clearSelection()
            self.tree.setCurrentIndex(QModelIndex())
        menu = QMenu(self.tree)
        folder_act = menu.addAction("📁  New folder…")
        add_act = menu.addAction("＋  Add playlists…")
        add_dir_act = menu.addAction("📂  Add a folder of playlists…")
        node = (self._node_at(item.data(0, ROLE_KEY) or "")
                if item is not None else None)
        refresh_act = (menu.addAction("🔄  Refresh from disk")
                       if node is not None and node.get("source") else None)
        into = (self._add_load_into(menu)
                if node is not None and node.get("m3u") else {})
        menu.addSeparator()
        rename_act = menu.addAction("✎  Rename…")
        remove_act = menu.addAction("🗑  Remove from tree")
        rename_act.setEnabled(item is not None)
        remove_act.setEnabled(item is not None)
        chosen = menu.exec(self.tree.viewport().mapToGlobal(pos))
        if chosen is folder_act:
            self._add_folder()
        elif chosen is add_act:
            self._add_playlists()
        elif chosen is add_dir_act:
            self._add_playlist_folder()
        elif chosen is refresh_act and refresh_act is not None and node is not None:
            self._refresh_linked(node)
        elif chosen in into and item is not None:
            self._load_key_into(item.data(0, ROLE_KEY), *into[chosen])
        elif chosen is rename_act:
            self._rename()
        elif chosen is remove_act:
            self._remove()
