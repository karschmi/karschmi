# Editing the silent-speech EMG project overview

The PNGs under `poster/` are rendered from the two HTML files in this folder.
Edit the HTML, then re-render:

```bash
python render.py --title -o poster/full/emg_$(date +%Y-%m-%d_%H%M).png
python render.py --title -i project_overview_short.html -o poster/short/emg_short.png
```

Pass an **absolute** `-o` path if the shell's working directory is not this folder;
a relative one resolves against `render.py`'s own directory, and the trim step then
re-trims a stale PNG instead of writing a new one.

Notes

- Same construction as the other posters: one fixed 2400px-wide `.poster` div, shot
  at 1.5x -> 3600px PNG, then trimmed to its content. Height follows the content.
- `poster.css` and `render.py` are byte-identical copies of `projects/_shared/`, so
  this folder can be copied into the research repo and still render.
- `project_overview.html` is the full APPROACH / RESULT poster, two panels:
  **Recorded sEMG Dataset** on the left (electrode sites, the carrier-frame structure
  of the 39 phoneme targets, one trial's signal) and **Model Architecture Evaluation**
  on the right (trial -> encoder -> CTC head, with the greedy decode inline below). Each panel is a single hand-written SVG, deliberately with
  almost no prose — anything that needs a sentence belongs in the README, not here.
  `project_overview_short.html` is the key-idea teaser the README embeds.
- The EMG traces in both posters are **real**, not drawn: one silent trial of the
  prompt `buub` (`data/consulting/S026/silent/0654`), conditioned exactly as the
  pipeline does at train time — band-pass 20-249 Hz, mains notch at 50 Hz and its
  harmonics — and each channel scaled to its own peak so the quiet channels stay
  readable. They are baked into the HTML between the `<!-- traces:start -->` and
  `<!-- traces:end -->` markers; `assets/make_traces.py` rewrites those two blocks
  in place from the corpus, and nothing else in the posters is generated.
- That trial was picked for having its activity near the middle of the 3.5 s: most
  trials articulate later and run past the end, which reads badly at poster size.
- An earlier version shaded a 1.25-2.25 s "target window" over the traces. It is gone,
  and should stay gone: the offsets it was derived from (`target_on_s` / `target_off_s`
  plus the 500 ms `padding_ms`, all in the recorder's `session.json`) are read by
  nothing in `src/`, so the alignment was an inference, and the band also implied the
  model crops to it. It does not — see the next point.
- Both posters are monochrome on purpose — no accent colour anywhere. `poster.css`
  still defines `--blue`; nothing here uses it, and emphasis is carried by weight and
  by the heavier `.boxk` stroke instead.
- RESULT says only **Work in Progress**: no score is claimed on the poster yet. The
  reference run's figures, when they are wanted, are 51% prompt top-1, test PER 0.1663
  and test MPER 0.4897 — all from
  `runs/ablations_old/features/result_061220261900/lstm_summary_s7/performance_reports/`.
  Note that the 51% is a closed-set number: `_score_prompts` in `src/visuals_per_run.py`
  projects each decode onto the nearest of the 39 legal prompt labels by edit distance.
  The model itself is a CTC transducer and is free to emit anything.
- The right panel is deliberately coarse: the backend is what the ablations vary, so
  it is drawn as one blue **Encoder** box holding three candidate chips rather than as
  a fixed stack of layers. Tensor shapes and stage counts were taken out on purpose —
  put a new backend in as a fourth chip, don't redraw the flow.
- The model is **not** a window classifier. `src/data/dataset.py` loads the whole saved
  trial, `emg_to_features` frames all 1750 samples into 108 feature frames, and CTC runs
  over the full sequence; nothing reads `onset_sample`, `target_on_s` or `padding_ms`.
  The only windowing is the recorder's: every trial was cut as a fixed 2.5 s window plus
  500 ms padding each side, before this repo sees it. The caption on the traces says so.
- The head appears in both posters: a hand-written SVG path, not traced from a photo.
  The eight electrode dots sit where the session's `channel_map` puts them — chin,
  lips, cheek, under the jaw and down the throat. The full poster draws the same
  group scaled by 0.74; move the `translate(...) scale(...)` on it, not the path.
- The prompt structure is the dataset's whole point: 24 consonants in an `a_a` frame
  and 15 vowels in a `b_b` frame, 39 in total, each recorded once silently and once
  aloud. Only the boxed middle slot varies, which is also why MPER scores that slot
  alone.
- `533 min in total` is every recorded trial of both modes: (4361 + 4781) x 3.5 s.
  Per mode that is 254 min silent and 279 min vocalised, and a run trains on one mode
  at a time — the chips name the two modes, the total sizes the corpus.
- Trial counts and the 39 prompts come from any run's `data_reports/data_overview.txt`.
  The cross-mode pretraining result (0.539 -> 0.501 test MPER, mean of three seeds,
  `runs/ablations_old/pretrain/result_061220261626/summary.txt`) and the 0.15 gap
  between frame statistics and raw samples
  (`runs/ablations_old/features/result_60ep_171220260213/summary.txt`) were dropped
  from the poster to keep it readable — they are separate runs on a different
  backend from the 51% figure, and saying so takes more words than the poster has.

Source project: SEMG-Sandbox (private)
