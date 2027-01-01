# Studio Collection 01 — Paper Documentary

The creator picks a real, rendered template video, not someone else's reference link. The new renderer composites independently moving photographic/illustrative paper layers, art-directed scenes, a conceptual route trace, independently animated compass needle and original paper transitions. The agent (not FFmpeg or Pillow) understands and edits speech and selects relevant shots. No automatic claim of virality or exact historical reconstruction.

## Ready-to-preview templates

| ID | Visual grammar |
|---|---|
| paper-archive | Torn paper, vintage editorial type, textured skies, flying/depth-separated cutouts, layered horizon and chronological reveals. |
| paper-editorial | Black/ivory/red magazine collage, oversized cutouts, contrast, bolder type, staggered subjects and abrupt purposeful compositions. |
| paper-dossier | Dark technical paper, abstract contour grid, animated trace, pinned evidentiary layers and fine annotation. |

```sh
python scripts/documentary_templates.py
python scripts/documentary_templates.py --gallery NEW_FOLDER --category history --lang ru
python scripts/documentary_templates.py --assets
```

The gallery is a local HTML index with the original shipped MP4s, matching posters and a collapsible visual collection of all 24 cutouts. The template ID is copyable; it does not publish or send anything. The examples use original generated illustration assets, not another creator's video or audio. Gallery clips are deliberately silent.

## Asset library

24 original independently compositable transparent subjects: historic aircraft, compass, mineral specimen, cloud, field geologist, tents, mine, town, excavator, surveyor, steppe, notebook, clock, camera, magnifier, eye, phone, computer, book, bulb, papers, globe, headphones, hand. These are illustrations, not verified archival records. No specific person's face or historical aircraft model is claimed. See [asset provenance](../assets/ARTWORK.md).

Find IDs and tags with `--assets`. Custom assets can be supplied independently in an optional top-level map (no URL fetch/import):

```json
"custom_assets": {
  "my-product": "./approved-product-cutout.png",
  "diagram": "./original-diagram.png"
}
```

Use existing local PNG/JPEG/WebP images up to 25 MiB/20 megapixels each. Transparent cutouts have the clearest paper composition; opaque images appear as mounted photo elements. Use original or authorized illustrations if no bundled asset matches. Don't present an inaccurate asset or abstract route trace as actual visual evidence.

## Plan field reference

In addition to the [base plan](plan.md):

- Set `source_has_visible_captions: false` **only after checking** that the actual video has no visible captions. The Studio path refuses to cover or duplicate existing captions. If an already-captioned recording needs other full-frame insert treatment, use a custom workflow that preserves that exact caption information.
- 9:16 even output dimensions; 24/25/30/50/60 FPS. Use 1080 × 1920 for deliverable and 540 × 960 for fast proof. `--art-width 720` renders independent layers at 720 × 1280 and scales to deliverable resolution. Use 1080 for native-resolution cutouts if time/resources permit.
- Each variant must use `template` (one of the three IDs) and `scenes`. Do not include legacy `style`, `graphics`, or `sound_design` fields. Identical narration cut sequences are allowed only when the template/scene plans are genuinely different; identical shot plans plus names are rejected. Use meaningful creative hypotheses.
- Each scene's `start`, `end` count seconds **from the final edit start**, ordered and non-overlapping, quantized to video frames, >= 0.65 seconds and within the cut length. Time outside these windows shows the original source. Pick 1–4 meaningful asset IDs with `objects`.
- `kind` selects a real arrangement: `landscape`, `route` (moving hero + background), `artifact`, `evidence`, `timeline`, `comparison` (>=2 objects), `collage`.
- Optional text: `headline` <= 72 chars, `eyebrow` <= 36, `detail` <= 100, `date` <= 18, all drawn and fit to safe margins. Use short, meaningful typography; not a transcript of each sentence. Only use actual dates/claims. `transition`: `cut`, `paper` (short torn sheet reveal), `slide` (short directional reveal).
- `layout`: `paper` (default editorial staging) or `full-bleed` (expanded landscape/color field). Vary layouts across the actual narrative.
- Optional `motion` maps independently moving foreground object IDs to their word-synchronized choreography: `enter` (seconds relative to this scene), `ease` (0.08–1.5 s), `entrance` (rise, left, right, drop, zoom, cut), `move` (float, pan-left, pan-right, push, pull, tilt, still), and `emphasis` (optional local timestamp for a short scale accent). Background steppe/cloud layers in landscape shots have their own automatic parallax. For example, `"motion":{"compass":{"enter":0.1,"entrance":"zoom","move":"push","emphasis":2.2}}`. Use strong movement on actual phrase beats rather than adding random effects. The default also animates independent layers.
- `voice_gain_db` from -12 to +12, default 0. Inspect source audio first. `paper_sound`: `none` (default), `paper` (quiet original nonmusical rustles at scene cuts, no external samples). Source speech remains the original recording. Optional reviewed `captions` are rendered after B-roll assembly.

```json
{
  "source": "my-recording.mp4",
  "source_has_visible_captions": false,
  "width": 1080,
  "height": 1920,
  "fps": 30,
  "framing": "auto",
  "variants": [{
    "name": "archive-example",
    "hypothesis": "A narrated historical discovery gains depth and visual context.",
    "segments": [[0, 8], [10, 18]],
    "template": "paper-archive",
    "paper_sound": "paper",
    "scenes": [
      {"kind": "route", "start": 2, "end": 7, "objects": ["plane", "cloud", "steppe"], "headline": "Across the steppe", "transition": "paper"},
      {"kind": "artifact", "start": 7, "end": 11, "objects": ["compass"], "headline": "An unusual reading"},
      {"kind": "evidence", "start": 11, "end": 16, "objects": ["geologist", "ore", "notebook"], "headline": "A discovery", "transition": "paper"}
    ]
  }]
}
```

This is schema illustration, not a universal storyboard. Choose shot subject and timing from the actual narration. For captions, use reviewed real source-relative cues described in [framing and captions](framing-captions.md).

## Render

```sh
uv run --no-project --with pillow python scripts/documentary.py plan.json --out NEW_EXPORTS --dry-run
uv run --no-project --with pillow python scripts/documentary.py plan.json --out NEW_EXPORTS --art-width 720
```

Or `python -m pip install Pillow` within a dedicated virtual environment, then invoke with that Python. FFmpeg/ffprobe and Unicode system fonts required. No extra paid service. The compositing engine replaces its scenes with animated images, not ASS boxes. It then uses the original edit's audio and optionally reviewed subtitles. Existing input files are untouched; render failures do not expose partially encoded output as final. A verified report contains timings, chosen templates and real media metadata. Inspect actual frames and listen to the narration before delivery.
