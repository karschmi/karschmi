"""Redraw the EMG traces baked into the two posters.

The polylines between the `<!-- traces:start -->` and `<!-- traces:end -->`
markers in each HTML file are the only generated part of the posters; every
other coordinate is written by hand. This script conditions one trial of the
corpus exactly as the pipeline does at train time — band-pass 20-249 Hz, mains
notch at 50 Hz and its harmonics — and rewrites those two blocks in place.

    python assets/make_traces.py                    # default corpus location
    python assets/make_traces.py --repo path/to/SEMG-Sandbox

Needs numpy and scipy, and a checkout of the research repo with its data.
"""

import argparse
import re
from pathlib import Path

import numpy as np
from scipy.signal import butter, iirnotch, sosfiltfilt, tf2sos

HERE = Path(__file__).resolve().parent.parent

TRIAL = "data/consulting/S026/silent/0654_emg.npy"
FS = 500.0

def conditioned(path):
    emg = np.load(path).astype(np.float64)
    if emg.shape[0] == 8 and emg.shape[1] != 8:
        emg = emg.T
    sos = butter(4, [20.0, 249.0], btype="bandpass", fs=FS, output="sos")
    emg = sosfiltfilt(sos, emg, axis=0)
    notches = [tf2sos(*iirnotch(50.0 * k, 30.0, fs=FS)) for k in (1, 2, 3, 4)]
    return np.asarray(sosfiltfilt(np.vstack(notches), emg, axis=0))


def block(emg, x0, x1, y0, pitch, amp):
    xs = np.linspace(x0, x1, emg.shape[0])
    out = []
    for lane in range(8):
        y = y0 + lane * pitch
        out.append(f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" class="track"/>')
    for lane in range(8):
        v = emg[:, lane]
        ys = y0 + lane * pitch - v / np.abs(v).max() * amp
        points = " ".join(f"{a:.1f},{b:.1f}" for a, b in zip(xs, ys))
        out.append(f'<polyline class="sig" points="{points}"/>')
    return "\n          ".join(out)


def rewrite(path, body):
    text = path.read_text(encoding="utf-8")
    patched, hits = re.subn(
        r"<!-- traces:start -->.*?<!-- traces:end -->",
        lambda _: f"<!-- traces:start -->\n          {body}\n          <!-- traces:end -->",
        text, count=1, flags=re.S)
    if not hits:
        raise SystemExit(f"no traces block found in {path.name}")
    path.write_text(patched, encoding="utf-8")
    print(path.name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, default=Path(r"D:/01 - Dokumente/00 - sEMG/SEMG-Sandbox"),
                    help="checkout of the research repo the trial is read from")
    args = ap.parse_args()

    emg = conditioned(args.repo / TRIAL)
    rewrite(HERE / "project_overview.html", block(emg, 30, 1580, 416, 30, 13))
    rewrite(HERE / "project_overview_short.html", block(emg, 440, 1080, 112, 54, 23))


if __name__ == "__main__":
    main()
