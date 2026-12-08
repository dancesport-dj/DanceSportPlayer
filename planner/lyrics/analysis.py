"""📝 One track from file to stored lyrics: skip it by name, give the
transcriber the language when the app knows it, stop a looping transcriber,
and derive the flags from what came out.

Runs in the worker process (planner.lyrics.worker); `transcriber` is
anything with `model_tag` and `transcribe(path, language)` returning
(the segments' texts, language, probability or None).
"""
import logging
from pathlib import Path

from planner.lyrics import text_checks as tc
from planner.lyrics.store import STATUS_FAILED, STATUS_LOOP, STATUS_OK, STATUS_SKIPPED, Lyrics

log = logging.getLogger("dancesport.lyrics")


def _name(path: Path) -> str:
    """What the name checks read: the two folders above the file and its name,
    where "(Instrumental)", "Explicit" or "Russian Hits" are written."""
    return " / ".join(part for part in (path.parent.parent.name, path.parent.name, path.stem)
                      if part)


def language_hint(path: Path) -> str | None:
    """The language the app knows without listening: from the folder or file
    name, else from the ID3 TLAN tag."""
    lang = tc.language_from_name(_name(path))
    if lang:
        return lang
    try:
        import mutagen
        tags = mutagen.File(str(path)).tags
        frame = tags.get("TLAN") if tags is not None else None
    except Exception:  # noqa: BLE001 - any unreadable file just has no tag language
        return None
    return tc.language_from_tag(str(frame.text[0])) if frame is not None and frame.text else None


def analyse(path: Path, transcriber) -> Lyrics:
    path = Path(path)
    name = _name(path)
    if tc.instrumental_by_name(name):
        return Lyrics(text="", model=transcriber.model_tag, status=STATUS_SKIPPED,
                      derived=tc.derive_skipped(name, path.stem))
    hint = language_hint(path)
    lines, status = [], STATUS_OK
    try:
        segments, lang, prob = transcriber.transcribe(path, hint)
        guard = tc.LoopGuard()
        for text in segments:
            lines.append(text.strip())
            if guard.looping(text):
                status = STATUS_LOOP
                break
    except Exception as exc:  # noqa: BLE001 - a broken file must not end the whole run
        log.warning("📝 Lyrics: could not transcribe\nfile: %s\nerror: %s", path, exc)
        return Lyrics(text="", model=transcriber.model_tag, status=STATUS_FAILED,
                      derived={"error": str(exc)})
    if status == STATUS_LOOP:
        log.info("📝 Lyrics: the transcriber looped, kept what came before\nfile: %s", path)
    derived = tc.derive(lines, lang, prob, name=name, title=path.stem)
    return Lyrics(text="\n".join(lines), derived=derived, model=transcriber.model_tag,
                  status=status)
