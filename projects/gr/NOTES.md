# Editing the Guided Research project overview

The PNGs under `poster/` are rendered from the two HTML files in this folder.
Edit the HTML, then re-render:

```bash
python render.py --title -o poster/full/gr_$(date +%Y-%m-%d_%H%M).png
python render.py --title -i project_overview_short.html -o poster/short/gr_short.png
```

Pass an **absolute** `-o` path if the shell's working directory is not this folder;
a relative one resolves against `render.py`'s own directory, and the trim step then
re-trims a stale PNG instead of writing a new one.

Notes

- Same construction as the other posters: one fixed 2400px-wide `.poster` div, shot
  at 1.5x -> 3600px PNG, then trimmed to its content. Height follows the content.
- `poster.css` and `render.py` are byte-identical copies of `projects/_shared/`, so
  this folder can be copied into the research repo and still render.
- `project_overview.html` is the full APPROACH / RESULT poster.
  `project_overview_short.html` is the key-idea teaser the README embeds.
- The blue wire from **One evaluation unit** into the **fit · predict** box is drawn
  by the inline script at the bottom of the full poster, which measures the laid-out
  boxes. Move either element and the wire follows on its own.
- The trajectory curve in the short poster is a **schematic**, not measured data —
  the trajectory itself is still to be produced. The numbers in the full poster's
  RESULT section are real: they come from the TabArena reproduction run
  (`run/test_27112026_2049`) described in the research repo's README.

Source project: <https://github.com/karschmi/gr_pfn_trajectory>
