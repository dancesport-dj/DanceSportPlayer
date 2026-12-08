"""📝 The Whisper small model: where it comes from, and its download.

One pinned revision per engine (planner.lyrics.transcriber: CTranslate2's
files for faster-whisper, the ggml file for whisper.cpp on a Mac), every file
checked against its SHA-256, so a build and a download carry the model the
lyrics tests ran on. The planner builds bundle
it (tools/assets/fetch_whisper_model.py fetches it at build time); the player
build does not, and downloads it into the data folder once the operator says
yes (Marcel: "dont bundle model but download with a ask dialog").

Through `planner.tls`: a TLS-intercepting antivirus re-signs huggingface.co
with a CA only the system store has, and a certifi-only client fails there.
"""
import hashlib
import http.client
import urllib.request
from collections.abc import Callable
from pathlib import Path

from planner.lyrics import transcriber
from planner.tls import tls_context

URL = "https://huggingface.co/{repo}/resolve/{rev}/{name}"


# Per engine tag: (repository, revision, {name: SHA-256 at that revision},
# the MB the ask dialog names).
PINS = {
    transcriber.FASTER_WHISPER.tag: (
        "Systran/faster-whisper-small", "536b0662742c02347bc0e980a01041f333bce120", {
            "config.json": "b55496ac7940a7ae47d2c01eab40edfd8701feec1229d9cce3b40014383fb828",
            "model.bin": "3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671",
            "tokenizer.json": "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab",
            "vocabulary.txt": "34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913",
        }, 465),    # model.bin is 461 MB of it
    transcriber.WHISPER_CPP.tag: (
        "ggerganov/whisper.cpp", "5359861c739e955e79d9a303bcbc70fb988958b1", {
            "ggml-small.bin": "1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b",
        }, 488),    # 487,601,967 bytes
}


REPO, REVISION, FILES, SIZE_MB = PINS[transcriber.MODEL_TAG]
CHUNK = 1 << 20


class FetchError(Exception):
    """The download failed, came out wrong, or was cancelled."""


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def _announced_length(response) -> int | None:
    """The Content-Length the server announced, when it sent a usable one."""
    headers = getattr(response, "headers", None)
    try:
        return int(headers.get("Content-Length")) if headers else None
    except (TypeError, ValueError):
        return None


def fetch(dest: Path, progress: Callable[[int], None] | None = None,
          cancelled: Callable[[], bool] | None = None,
          urlopen=urllib.request.urlopen) -> None:
    """Fetch every file not already in `dest` with the right hash. Each one is
    written to a `.part` file first and moved in place only when its hash is
    right, so a cancelled or broken download never looks finished.
    `progress` gets the bytes fetched so far."""
    dest.mkdir(parents=True, exist_ok=True)
    done = 0
    for name, sha in FILES.items():
        target = dest / name
        if target.is_file() and sha256(target) == sha:
            continue
        part = target.with_name(name + ".part")
        digest = hashlib.sha256()
        url = URL.format(repo=REPO, rev=REVISION, name=name)
        try:
            with urlopen(url, timeout=60, context=tls_context()) as response, \
                    part.open("wb") as out:  # nosec B310: fixed https URL
                expected = _announced_length(response)
                got = 0
                while chunk := response.read(CHUNK):
                    if cancelled and cancelled():
                        raise FetchError("cancelled")
                    digest.update(chunk)
                    out.write(chunk)
                    got += len(chunk)
                    done += len(chunk)
                    if progress:
                        progress(done)
            if expected is not None and got < expected:
                raise FetchError(f"{name}: the connection dropped after {got} of {expected} bytes")
        except FetchError:
            part.unlink(missing_ok=True)
            raise
        except (OSError, http.client.HTTPException) as exc:   # IncompleteRead is no OSError
            part.unlink(missing_ok=True)
            raise FetchError(f"{name}: {exc}") from exc
        if digest.hexdigest() != sha:
            part.unlink()
            raise FetchError(f"{name}: SHA-256 {digest.hexdigest()}, expected {sha}")
        part.replace(target)
