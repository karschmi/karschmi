# Editing the MemAct project overview

`project_overview.png` in this folder is rendered from `project_overview.html`.
Edit the HTML, then re-render:

```bash
python render.py            # -> project_overview.png (title hidden, for the README)
python render.py --title    # full poster, <h1> included (the legacy/ variant)
```

Notes

- The poster is one fixed 2400px-wide `.poster` div, shot at 1.5x -> 3600px PNG,
  then trimmed to its content. Height follows the content automatically.
- The file is fully self-contained: no external CSS, fonts or images.
- The blue wire from **Retrieve** into the memory frame is drawn by the inline
  script at the bottom of the HTML, which measures the laid-out boxes. If you
  move those two elements, the wire follows on its own.
- `render.py` auto-detects a browser (Playwright's Chromium, then Chrome, then
  Edge). Only Pillow is needed on the Python side.
- `legacy/` holds the previous version of the image, kept for reference.
