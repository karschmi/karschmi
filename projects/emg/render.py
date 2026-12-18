"""Render project_overview.html to project_overview.png.

The poster is a fixed 2400px-wide document, rendered at 1.5x and then trimmed
to its content, so the PNG carries the poster's own padding and nothing else.
A poster that fixes its own canvas height keeps it; one that does not is
simply as tall as its content.

    python render.py                 # README version (no <h1>, title lives in the markdown)
    python render.py --title         # full poster, title included
    python render.py -o other.png    # write somewhere else

This file is kept byte-identical in every project, so a poster folder can be
copied back to its own repository and still render.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent

CSS_WIDTH = 2400      # .poster width in poster.css
SCALE = 1.5           # device pixel ratio -> 3600px wide output
PAD_TOP = 50          # .poster padding, top    (CSS px)
PAD_BOTTOM = 60       # .poster padding, bottom (CSS px)
TALL = 4000           # render height; trimmed down afterwards

BROWSERS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def find_browser() -> str:
    pw = Path(os.path.expandvars(r"%LOCALAPPDATA%\ms-playwright"))
    if pw.is_dir():
        # newest installed playwright chromium first
        cands = sorted(pw.glob("chromium*/chrome-win*/chrome.exe"), reverse=True)
        if cands:
            return str(cands[0])
    for path in BROWSERS:
        if path and Path(path).is_file():
            return path
    for name in ("chrome", "chromium", "msedge"):
        found = shutil.which(name)
        if found:
            return found
    sys.exit("No Chromium/Chrome/Edge binary found - edit BROWSERS in render.py.")


def shoot(html: Path, out: Path) -> None:
    browser = find_browser()
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run(
            [
                browser,
                "--headless",
                "--disable-gpu",
                "--hide-scrollbars",
                "--no-sandbox",
                f"--user-data-dir={profile}",
                f"--force-device-scale-factor={SCALE}",
                f"--window-size={CSS_WIDTH},{TALL}",
                "--virtual-time-budget=5000",
                f"--screenshot={out}",
                html.resolve().as_uri(),
            ],
            capture_output=True,
            check=False,
        )
    if not out.is_file():
        sys.exit("Browser produced no screenshot.")


def trim(path: Path) -> None:
    """Crop to the poster's content, restoring its own top/bottom padding."""
    img = Image.open(path).convert("RGB")
    # white is the page background; bbox of everything that is not white
    mask = Image.eval(img, lambda v: 0 if v > 250 else 255).convert("L")
    box = mask.getbbox()
    if box is None:
        sys.exit("Rendered page looks blank.")
    top = max(0, box[1] - round(PAD_TOP * SCALE))
    bottom = min(img.height, box[3] + round(PAD_BOTTOM * SCALE))
    img.crop((0, top, round(CSS_WIDTH * SCALE), bottom)).save(path, optimize=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", action="store_true",
                    help="keep the <h1> (full poster); default hides it for the README")
    ap.add_argument("-i", "--input", default=HERE / "project_overview.html", type=Path)
    ap.add_argument("-o", "--output", default=HERE / "project_overview.png", type=Path)
    args = ap.parse_args()

    source = args.input
    scratch = None
    try:
        if not args.title:
            html = re.sub(r"</style>", "h1 { display:none; }\n</style>",
                          source.read_text(encoding="utf-8"), count=1)
            # beside the original, so href="poster.css" and assets/ still resolve
            scratch = source.with_name(f".render-{source.name}")
            scratch.write_text(html, encoding="utf-8")
            source = scratch
        shoot(source, args.output)
    finally:
        if scratch is not None and scratch.is_file():
            scratch.unlink()

    trim(args.output)
    w, h = Image.open(args.output).size
    print(f"{args.output}  {w}x{h}")


if __name__ == "__main__":
    main()
