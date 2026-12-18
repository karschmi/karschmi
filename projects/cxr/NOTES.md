# Editing the CXR project overview

`project_overview.png` in this folder is drawn by `make_overview_figure.py`.
There is no HTML or vector source: the layout *is* that Python file (Pillow),
so editing the figure means editing the constants and the `build()` function.
Re-render with:

```bash
python make_overview_figure.py            # -> project_overview.png (headline cropped, for the page)
python make_overview_figure.py --title    # full poster, headline included (the legacy/ variant)
python make_overview_figure.py -o x.png   # write somewhere else
```

Notes

- The poster is authored in 1x units on a fixed `W, H = 1800, 1354` canvas and
  supersampled by `S = 2`, so everything is drawn at 3600x2708 and resized down
  on save. Change `W, H` and the layout constants right below them
  (`M`, `BOX_W`, `BOX_TOP`, `BOX_BOT`, `PANEL_Y`, ...) to move things around —
  the canvas height does **not** follow the content, it is fixed.
- The default render crops the top `TITLE_H = 120` px, because the page already
  carries the title. `--title` keeps that band; that is exactly the image in
  `legacy/`. Both variants re-render bit-identical to the committed PNGs.
- Every number in the figure is read from `data/`, nothing is hard-coded:
  - `data/classifier/runs/*_ref/metrics.json` -> downstream AUROC
  - `data/classifier/runs/synthetic_filtered_slurm_ref/filter_oracle_metadata_*.json`
    -> oracle yield (kept / total, threshold)
  - `data/results/finetune_viz/fdd.csv` -> FDD scores (loaded into `data['fdd']`
    by `load_data()`, but currently not drawn anywhere in `build()`)
  - `data/results/cheff_{base,lora}_pcxr.png` -> the sample sheets the thumbnails
    are cut from (column 0 of each sheet carries a burnt-in caption and is skipped)
  `data/` is a copy of those files from the `applied_dl` repo; if the script is
  dropped back into `applied_dl/visuals/` it falls back to the repo layout on its own.
- Theme: the CV palette in `LIGHT` (a `DARK` dict exists but `main()` only renders
  light). Cambria is used when installed, with Georgia / DejaVu Serif as fallbacks —
  on a machine without Cambria the metrics shift slightly and text may re-wrap.
- Only Pillow is needed. No browser, unlike the memact poster.
- `legacy/` holds the previous version of the image, kept for reference.
