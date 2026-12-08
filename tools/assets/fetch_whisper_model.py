"""📝 Fetch the Whisper small model the planner builds bundle for the lyrics analysis.

    py -m tools.assets.fetch_whisper_model     (into models/whisper-small, on a Mac
                                               models/whisper-small-ggml)

build_exe.bat, build_app.sh and build_linux.sh run this for every flavor but
the player; dancesport.spec then bundles the folder, and
planner.lyrics.transcriber.model_dir finds it. The player build downloads the
model at first use instead, after asking. The folder is git-ignored.

The pin (repository, revision, SHA-256 per file) and the download itself are
planner.lyrics.model_fetch's, so a build and an in-app download fetch the same
model. A file already there with the right hash is not fetched again.
"""
import io
import sys
from pathlib import Path

from planner.lyrics import model_fetch, transcriber

DEST = Path(__file__).resolve().parents[2] / "models" / transcriber.ENGINE.dir_name


def main() -> None:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    print(f"Fetching {model_fetch.REPO} into {DEST} …")
    try:
        model_fetch.fetch(DEST)
    except model_fetch.FetchError as exc:
        sys.exit(f"❌ {exc}")
    print(f"Whisper model ready in {DEST}")


if __name__ == "__main__":
    main()
