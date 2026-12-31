"""Build a flat, self-contained Hugging Face Static Space from an explicit file list."""

import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


def build(folder):
    folder.mkdir(parents=True, exist_ok=True)
    files = {
        name: (SITE / name).read_bytes()
        for name in (
            "index.html",
            "app.js",
            "style.css",
            "mark.svg",
            "ridge.svg",
            "games.json",
            "social.png",
        )
    }
    files["README.md"] = (ROOT / "spaces/README.md").read_bytes()
    files["LICENSE"] = (ROOT / "LICENSE").read_bytes()
    if len(json.loads(files["games.json"])) != 6:
        raise ValueError("Expected six offline games")
    html = files["index.html"].decode("utf-8")
    html = html.replace(
        '<a href="https://', '<a target="_blank" rel="noopener noreferrer" href="https://'
    )
    html = html.replace('<a id="guide"', '<a target="_blank" rel="noopener noreferrer" id="guide"')
    files["index.html"] = html.encode("utf-8")
    with ZipFile(folder.parent / "werewolf-space.zip", "w", ZIP_DEFLATED) as archive:
        for name, data in files.items():
            (folder / name).write_bytes(data)
            archive.writestr(name, data)


if __name__ == "__main__":
    build(ROOT / "dist" / "space")
