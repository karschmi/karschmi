"""Render the CXR project overview figure for the portfolio page.

The whole poster is drawn here with Pillow - there is no external asset to
edit, the layout *is* this file. Numbers are never hard-coded; they are read
from the reference runs copied into ``data/`` next to this script:

- ``data/classifier/runs/*_ref/metrics.json``                  -> downstream metrics
- ``data/classifier/runs/*_ref/filter_oracle_metadata_*.json`` -> oracle yield
- ``data/results/finetune_viz/fdd.csv``                        -> FDD scores
- ``data/results/cheff_{base,lora}_pcxr.png``                  -> sample sheets

The visual language follows the author's CV: Cambria throughout, black ink with
a single grey for secondary text, hyperlink blue as the only accent, ALL-CAPS
section headings, hairline rules instead of boxes or fills.

    python make_overview_figure.py            # -> project_overview.png (title cropped, for the page)
    python make_overview_figure.py --title    # full poster, headline included (the legacy/ variant)
    python make_overview_figure.py -o x.png   # write somewhere else

Needs: Pillow. Cambria (Windows) is used when present, Georgia / DejaVu Serif
are the fallbacks.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
from typing import Dict, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont

# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #

_HERE = os.path.dirname(os.path.abspath(__file__))
# Inputs live in ``data/`` beside this script; fall back to the repository
# layout (``visuals/`` inside applied_dl) when that folder is absent.
_ROOT = os.path.join(_HERE, "data")
if not os.path.isdir(_ROOT):
    _ROOT = os.path.dirname(_HERE)

RUNS = {
    "baseline": os.path.join(_ROOT, "classifier", "runs", "baseline_slurm_ref"),
    "synthetic": os.path.join(_ROOT, "classifier", "runs", "synthetic_slurm_ref"),
    "filtered": os.path.join(_ROOT, "classifier", "runs", "synthetic_filtered_slurm_ref"),
}
FDD_CSV = os.path.join(_ROOT, "results", "finetune_viz", "fdd.csv")
SHEET_BASE = os.path.join(_ROOT, "results", "cheff_base_pcxr.png")
SHEET_LORA = os.path.join(_ROOT, "results", "cheff_lora_pcxr.png")

RARE = ["Pneumonia", "Bronchiolitis", "Bronchitis", "Brocho-pneumonia"]

# --------------------------------------------------------------------------- #
# Theme — the CV palette
# --------------------------------------------------------------------------- #

S = 2  # supersampling factor; everything below is authored in 1x units

LIGHT = {
    "page": "#ffffff",
    "ink": "#000000",       # body text
    "ink2": "#595959",      # the CV's secondary grey
    "muted": "#8c8c8c",
    "rule": "#c8c8c8",
    "track": "#ececec",     # empty part of a bar
    "boxfill": "#f6f6f5",   # a touch darker than the page
    "barfill": "#eaeae7",   # the methodology bar inside a box
    "key": "#0563c1",       # the CV's hyperlink blue — marks what matters
    "plain": "#595959",     # the un-adapted / unfiltered condition
    "faint": "#bfbfbf",     # reference marks
    # the three classifier settings, as a white / grey / black ramp
    "d_real": "#111111",
    "d_syn": "#9a9a9a",
    "d_filt": "#ffffff",
}

DARK = {
    "page": "#121212",
    "ink": "#ffffff",
    "ink2": "#bfbfbf",
    "muted": "#8c8c8c",
    "rule": "#3a3a3a",
    "track": "#262626",
    "boxfill": "#1b1b1a",
    "barfill": "#262625",
    "key": "#5b9bd5",
    "plain": "#9a9a9a",
    "faint": "#6b6b6b",
    # the same ramp, inverted so it survives on the dark page
    "d_real": "#ffffff",
    "d_syn": "#8c8c8c",
    "d_filt": "#121212",
    # same ramp, inverted so the contrast survives on the dark page
    "d_real": "#121212",
    "d_syn": "#8c8c8c",
    "d_filt": "#ffffff",
}

_FONT_DIR = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
_FACES = {
    # (filename, ttc index) candidates, best first
    "regular": [("cambria.ttc", 0), ("georgia.ttf", 0), ("DejaVuSerif.ttf", 0)],
    "bold": [("cambriab.ttf", 0), ("georgiab.ttf", 0), ("DejaVuSerif-Bold.ttf", 0)],
    "italic": [("cambriai.ttf", 0), ("georgiai.ttf", 0), ("DejaVuSerif-Italic.ttf", 0)],
}
_font_cache: Dict[Tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    """Load a font face at ``size`` (1x units, scaled by S)."""
    key = (weight, size)
    if key not in _font_cache:
        for name, index in _FACES[weight]:
            path = name if os.path.isabs(name) else os.path.join(_FONT_DIR, name)
            try:
                _font_cache[key] = ImageFont.truetype(path, size * S, index=index)
                break
            except OSError:
                continue
        else:
            _font_cache[key] = ImageFont.load_default()
    return _font_cache[key]


# --------------------------------------------------------------------------- #
# Data
# --------------------------------------------------------------------------- #


def macro(metrics: Dict[str, Dict[str, float]], classes: Sequence[str], key: str) -> float:
    return sum(metrics[c][key] for c in classes) / len(classes)


def load_data() -> dict:
    metrics = {}
    for name, d in RUNS.items():
        with open(os.path.join(d, "metrics.json"), encoding="utf-8") as f:
            metrics[name] = json.load(f)

    fdd = {}
    with open(FDD_CSV, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            fdd[row["comparison"]] = float(row["fdd"])
            n_real = int(row["n_real"])

    oracle = {}
    for cls in RARE:
        p = os.path.join(RUNS["filtered"], f"filter_oracle_metadata_{cls}.json")
        with open(p, encoding="utf-8") as f:
            oracle[cls] = json.load(f)

    return {
        "metrics": metrics,
        "auroc": {k: macro(v, RARE, "auroc") for k, v in metrics.items()},
        "f1": {k: macro(v, RARE, "f1") for k, v in metrics.items()},
        # per-pathology AUROC change against the real-only baseline
        "delta": {
            run: {c: metrics[run][c]["auroc"] - metrics["baseline"][c]["auroc"] for c in RARE}
            for run in ("synthetic", "filtered")
        },
        "fdd": fdd,
        "fdd_n": n_real,
        "oracle_total": sum(o["total_evaluated"] for o in oracle.values()),
        "oracle_kept": sum(o["accepted"] for o in oracle.values()),
        "oracle_threshold": next(iter(oracle.values()))["threshold"],
    }


# --------------------------------------------------------------------------- #
# Drawing primitives (all coordinates in 1x units)
# --------------------------------------------------------------------------- #


class Canvas:
    def __init__(self, w: int, h: int, theme: dict):
        self.t = theme
        self.w, self.h = w, h
        self.img = Image.new("RGB", (w * S, h * S), theme["page"])
        self.d = ImageDraw.Draw(self.img, "RGBA")

    # -- text ------------------------------------------------------------- #
    def text(self, x, y, s, weight="regular", size=16, fill=None, anchor="la"):
        self.d.text((x * S, y * S), s, font=font(weight, size),
                    fill=fill or self.t["ink"], anchor=anchor)

    def width_of(self, s, weight="regular", size=16) -> float:
        return self.d.textlength(s, font=font(weight, size)) / S

    def rich(self, x, y, s, size=16, fill=None, max_w=None, leading=20,
             weight="regular", strong="bold"):
        """Draw a line with ``**bold**`` spans, wrapping greedily at ``max_w``."""
        words = []                       # (text, weight, space before it)
        gap = False
        for i, part in enumerate(s.split("**")):
            if not part:
                continue
            wt = strong if i % 2 else weight
            for k, chunk in enumerate(part.split(" ")):
                gap = gap or bool(k)
                if chunk:
                    words.append((chunk, wt, gap))
                    gap = False
        col = fill or self.t["ink"]
        space = self.width_of(" ", weight, size)
        cx, cy = x, y
        for text, wt, sp in words:
            wd = self.width_of(text, wt, size)
            adv = space if sp and cx > x else 0
            if max_w and cx > x and cx + adv + wd > x + max_w:
                cx, cy, adv = x, cy + leading, 0
            cx += adv
            self.d.text((cx * S, cy * S), text, font=font(wt, size), fill=col)
            cx += wd
        return cy + leading - y

    def bullets(self, x, y, items, size=16, fill=None, max_w=None,
                leading=24, item_gap=3, indent=16):
        """Square-marker bullet list; each item may carry ``**bold**`` spans."""
        col = fill or self.t["ink2"]
        cy = y
        for item in items:
            self.bar(x, cy + size * 0.42, 4, 4, col)
            cy += self.rich(x + indent, cy, item, size, col,
                            max_w=(max_w - indent) if max_w else None,
                            leading=leading) + item_gap
        return cy - y - item_gap

    def caps(self, x, y, s, size=16, fill=None, weight="regular", track=2.2, anchor="l"):
        """ALL-CAPS heading with letter tracking; ``anchor`` is 'l' or 'm'."""
        s = s.upper()
        total = sum(self.width_of(ch, weight, size) + track for ch in s) - track
        cx = x - total / 2 if anchor == "m" else x
        f = font(weight, size)
        col = fill or self.t["ink"]
        for ch in s:
            self.d.text((cx * S, y * S), ch, font=f, fill=col)
            cx += self.width_of(ch, weight, size) + track
        return total

    # -- shapes ----------------------------------------------------------- #
    def rule(self, x0, y, x1, color=None, width=1.0):
        self.d.rectangle([x0 * S, y * S, x1 * S, y * S + max(1, int(width * S)) - 1],
                         fill=color or self.t["rule"])

    def vrule(self, x, y0, y1, color=None, width=1.0):
        self.d.rectangle([x * S, y0 * S, x * S + max(1, int(width * S)) - 1, y1 * S],
                         fill=color or self.t["rule"])

    def bar(self, x, y, w, h, fill):
        self.d.rectangle([x * S, y * S, (x + w) * S, (y + h) * S], fill=fill)

    def box(self, x, y, w, h, color=None, width=1.2, fill=None):
        self.d.rectangle([x * S, y * S, (x + w) * S, (y + h) * S],
                         fill=fill or self.t["boxfill"],
                         outline=color or self.t["ink2"], width=max(1, int(width * S)))

    def arrow_down(self, x, y0, y1, color=None, width=1.6, head=7):
        col = color or self.t["ink2"]
        lw = max(1, int(width * S))
        self.d.line([x * S, y0 * S, x * S, y1 * S], fill=col, width=lw)
        self.d.line([(x - head) * S, (y1 - head) * S, x * S, y1 * S,
                     (x + head) * S, (y1 - head) * S], fill=col, width=lw, joint="curve")

    def dot(self, cx, cy, r, fill, ring=None, edge=None, edge_w=1.2):
        if ring:
            self.d.ellipse([(cx - r - 2.5) * S, (cy - r - 2.5) * S,
                            (cx + r + 2.5) * S, (cy + r + 2.5) * S], fill=ring)
        self.d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S],
                       fill=fill, outline=edge,
                       width=max(1, int(edge_w * S)) if edge else 0)

    def paste_square(self, img: Image.Image, x, y, size):
        px = int(size * S)
        self.img.paste(img.resize((px, px), Image.LANCZOS).convert("RGB"),
                       (int(x * S), int(y * S)))
        self.d.rectangle([x * S, y * S, (x + size) * S, (y + size) * S],
                         outline=self.t["rule"], width=S)

    def save(self, path: str):
        self.img.resize((self.w, self.h), Image.LANCZOS).save(path, optimize=True)


def crop_cell(sheet: Image.Image, row: int, col: int, inset: int = 5) -> Image.Image:
    """Crop one tile out of the 4x4 sample sheets (2px frame, 256px cells, 2px gutters)."""
    x0 = 2 + col * 258 + inset
    y0 = 2 + row * 258 + inset
    side = 256 - 2 * inset
    return sheet.crop((x0, y0, x0 + side, y0 + side))


# --------------------------------------------------------------------------- #
# Figure
# --------------------------------------------------------------------------- #

W, H = 1800, 1028
M = 64
CW = W - 2 * M

# Two boxes. Each opens with a shaded methodology bar holding its two steps,
# then shows what those steps produced.
STEP_GUT = 30
PAD = 26                                 # inner padding of the boxes
BOX_W = (W - 2 * M - STEP_GUT) / 2
BOX_AX, BOX_BX = M, M + BOX_W + STEP_GUT
AX, AW = BOX_AX + PAD, BOX_W - 2 * PAD   # content area inside each box
BX, BW = BOX_BX + PAD, BOX_W - 2 * PAD
STEP_W = AW                              # one step card per box
STEP_X = [AX, BX]

LABEL_COL = 180          # width of the CV-style label column
BOX_TOP, STEP_TOP = 210, 230
HANDOVER = 282           # below the step cards
BOX_BOT = 862
PANEL_Y = 318
PANEL_H = BOX_BOT - PANEL_Y - PAD
THUMB = 200
HEAD = 22                # section ("subtitle") size
SUBHEAD = 16             # panel heading size


def build(theme: dict, data: dict, out_path: str) -> None:
    c = Canvas(W, H, theme)
    t = theme

    # ----------------------------------------------------------- header --- #
    c.text(W / 2, 62, "Diffusion-Based Data Augmentation", "bold", 46, t["ink"], anchor="ma")

    c.rule(M, 152, W - M, t["ink"])

    # --------------------------------------------------------- approach --- #
    c.caps(M, 176, "Approach", HEAD, t["ink"], weight="bold")

    for bx in (BOX_AX, BOX_BX):
        c.box(bx, BOX_TOP, BOX_W, BOX_BOT - BOX_TOP)
        c.rule(bx, HANDOVER, bx + BOX_W, t["ink2"], 1.4)
        c.arrow_down(bx + BOX_W / 2, HANDOVER, HANDOVER + 22, t["ink"],
                     width=2.2, head=9)

    steps = [
        "Finetune diffusion model and generate synthetic samples",
        "Evaluate benefit of synthetic samples",
    ]
    for i, title in enumerate(steps):
        x = STEP_X[i]
        c.text(x + STEP_W / 2, STEP_TOP, title, "bold", 25, t["ink"], anchor="ma")
        if i < len(steps) - 1:
            c.text((x + STEP_W + STEP_X[i + 1]) / 2, STEP_TOP + 14, "→",
                   "bold", 26, t["ink"], anchor="mm")

    # ----------------------------------------------------------- panels --- #
    _panel_samples(c)
    _panel_downstream(c, data)

    # ------------------------------------------------------- conclusion --- #
    fy = BOX_BOT + 30
    c.rule(M, fy, W - M, t["ink"])
    c.caps(M, fy + 24, "Result", HEAD, t["ink"], weight="bold")
    c.text(W / 2, fy + 62,
           "The synthesized images do not help: even after filtering, the model’s "
           "performance does not increase significantly.",
           "regular", 29, t["ink"], anchor="ma")

    c.save(out_path)
    print(f"Written: {out_path}")


def _panel_samples(c: Canvas) -> None:
    t, y = c.t, PANEL_Y
    # One sheet row per pathology; the columns within a row are independent
    # samples of the same prompt, so each sheet may pick its own column.
    # Column 0 carries a burnt-in caption and is never used.
    classes = [("Pneumonia", 0), ("Bronchiolitis", 1), ("Bronchitis", 2)]
    thumb, tgap = THUMB, 16
    strip = len(classes) * thumb + (len(classes) - 1) * tgap
    x0 = AX + (AW - strip) / 2

    sheets = [
        (SHEET_BASE, "Before Finetuning:", "Adult",
         t["plain"], y, [3, 1, 2]),
        (SHEET_LORA, "After Finetuning:", "Pediatric",
         t["key"], y + thumb + 42, [1, 1, 1]),
    ]
    for path, tag, name, accent, row_y, picks in sheets:
        c.bar(AX, row_y + 4, 4, 14, accent)
        c.text(AX + 14, row_y, tag, "bold", 17, t["ink"])
        c.text(AX + 14 + c.width_of(tag, "bold", 17) + 8, row_y + 1,
               name, "regular", 16, t["ink2"])
        sheet = Image.open(path).convert("RGB")
        for i, (_, row) in enumerate(classes):
            c.paste_square(crop_cell(sheet, row, picks[i]), x0 + i * (thumb + tgap),
                           row_y + 24, thumb)

    # Both rows are prompted with the same pathology per column, so one
    # caption under the grid labels the column for either row.
    caption_y = sheets[-1][4] + 24 + thumb + 10
    for i, (name, _) in enumerate(classes):
        c.text(x0 + i * (thumb + tgap) + thumb / 2, caption_y, name,
               "regular", 16, t["ink2"], anchor="ma")


def _panel_downstream(c: Canvas, data: dict) -> None:
    """One dot plot: the macro score and its per-pathology breakdown."""
    t, y = c.t, PANEL_Y
    settings = [("Real", "baseline", t["d_real"], "bar"),
                ("+ synthetic", "synthetic", t["d_syn"], "dot"),
                ("+ synthetic filtered", "filtered", t["d_filt"], "dot")]
    auroc = data["auroc"]

    c.caps(BX, y, "Pathology classifier performance", 14, t["ink2"], track=1.8)
    # legend, right-aligned on the heading line
    legend_w = sum(16 + 8 + c.width_of(n, "regular", 14) + 22
                   for n, _, _, _ in settings) - 22
    lx = BX + BW - legend_w
    for name, _, col, kind in settings:
        if kind == "bar":
            c.bar(lx + 5, y + 1, 5, 15, col)
        else:
            c.dot(lx + 7, y + 8, 7, col, edge=t["ink2"])
        c.text(lx + 22, y - 2, name, "regular", 14, t["ink2"])
        lx += 16 + 8 + c.width_of(name, "regular", 14) + 22

    # Row 0 is the macro summary; the rest break it down per pathology.
    rows = [("Total", auroc, True)]
    rows += [(cls, {k: data["metrics"][k][cls]["auroc"] for _, k, _, _ in settings}, False)
             for cls in RARE]

    vals = [v for _, d, _ in rows for v in d.values()]
    pad = (max(vals) - min(vals)) * 0.22
    lo_ax, hi_ax = min(vals) - pad, max(vals) + pad

    plot_x = BX + LABEL_COL
    plot_w = BW - LABEL_COL - 24
    rows_top, row_h = y + 72, 82
    axis_y = rows_top + (len(rows) - 1) * row_h + 44

    def px(v):
        return plot_x + plot_w * (v - lo_ax) / (hi_ax - lo_ax)

    step = 0.05                                   # gridlines on round values
    tick = math.ceil(lo_ax / step) * step
    while tick < hi_ax:
        c.vrule(px(tick), rows_top - 26, axis_y, t["rule"])
        c.text(px(tick), axis_y + 10, f"{tick:.2f}", "regular", 13, t["muted"],
               anchor="ma")
        tick += step
    c.rule(plot_x, axis_y, plot_x + plot_w, t["ink2"])

    for i, (label, values, is_macro) in enumerate(rows):
        ry = rows_top + i * row_h
        c.text(BX, ry - 9, label, "bold" if is_macro else "regular", 17, t["ink"])
        c.rule(plot_x, ry, plot_x + plot_w, t["track"])
        if is_macro:
            c.rule(BX, ry + 40, BX + BW, t["rule"])
        # dots first, then the real-only bar on top: a near-tie stays readable
        for _, key, color, kind in reversed(settings):
            if kind == "bar":
                c.bar(px(values[key]) - 2.5, ry - 12, 5, 24, color)
            else:
                c.dot(px(values[key]), ry, 9, color, edge=t["ink2"])


TITLE_H = 120            # the headline band cropped off for the page version


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--title", action="store_true",
                    help="keep the headline (full poster); default crops it, "
                         "because the page already carries the title")
    ap.add_argument("-o", "--output", default=os.path.join(_HERE, "project_overview.png"),
                    help="output PNG (default: project_overview.png beside this script)")
    args = ap.parse_args()

    data = load_data()
    build(LIGHT, data, args.output)

    if not args.title:
        img = Image.open(args.output)
        img.crop((0, TITLE_H, img.width, img.height)).save(args.output, optimize=True)

    w, h = Image.open(args.output).size
    print(f"{args.output}  {w}x{h}")


if __name__ == "__main__":
    main()
