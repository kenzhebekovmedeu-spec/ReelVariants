# Kinetic Pulse (kinetic-pulse)

Use for high-energy explainers, creator stories, technology, business and talking-head edits when the narration has short, clear visual beats. This is a complete Studio editing grammar, not another FFmpeg color preset. The five native scene types use original perspective geometry, timed text masks, luminous projected rings and independently moving elements. No additional browser, stock download, music or paid model is required. Optional custom, silent WebGL/Remotion/HyperFrames inserts can be placed in the same edit.

## Edit to the spoken meaning

1. Review the whole source and timecodes. Establish a hook, context and payoff; remove genuinely irrelevant pauses/retakes, not important context. Preserve the real voice and captions.
2. Pick several different scene types, alternating on phrase boundaries with actual speaker or contextual footage, rather than applying every effect to every line. Keep quiet scenes quiet. Aim for a 1–4 second graphic beat, or longer only if wording warrants it; leave room for text to be read. For an energy-matched style choose one palette and one contrasting climax, not a random rainbow.
3. Write text and asset choices in the source/requested language. Translate only on request. Emphasis is not a fabricated quote or metric; exact words come from the reviewed transcript. Do not duplicate already visible captions or repeat a full caption verbatim as an unrelated headline. Use local original/authorized objects where they add evidence. The abstract contrast bars are illustrative, not a measured waveform/data chart.
4. Use actual timing, not arbitrary evenly spaced card animations. Set each item's `reveal_at` to the edit-relative phrase time minus that scene's start. For example, a word at 5.2s in a scene starting 4s reveals at 1.2s.
5. Before offering a template, show the real render and cover; never promise a replica of a third-party reference. The bundled geometry, type, compositions and example language are original. For a video with built-in captions use a caption-preserving workflow rather than replacing them.

## Native scene schema

All scenes have `kind`, `start`, `end` in **output/edit-relative seconds**, sorted and nonoverlapping, at least one second, within the narration cut timeline. These five native types share `headline` (required, max 56 characters), `detail` (optional 66 chars), `items` (short semantic labels), `reveal_at` (optional ordered local seconds, one per item), palette `acid`, `ice`, or `ember`. Omitted reveals are deterministic defaults, not transcript analysis. Use explicit timings for a real edit.

| Kind | Elements and intent |
| --- | --- |
| `type` | 2–4 short on-screen phrase beats, with a masked typographic climax and motion rails. Keep each item to 1–3 words. |
| `orbit` | 1–3 annotation labels around a related rotating perspective object and orbiting signals; choose `symbol`: `signal`, `frame`, `play`, `target`, `spark`, or supply one relevant `objects` image ID. |
| `cascade` | Exactly 3 semantic steps, separate tilted illuminated depth planes, actual projected connectors; optional exactly 3 related local image IDs. |
| `contrast` | Exactly 2 actual contrasting states, a diagonal visual split, independent timed reveal; optional exactly 2 local image IDs. Abstract bars are illustrative. |
| `shards` | Impact title with independently rotating perspective fragments and 0–2 short payoff labels; prefer one decisive message. |

Example (inside a reviewed plan variant):

```json
{
  "name": "kinetic-story",
  "hypothesis": "A coherent, phrase-led visual explanation",
  "template": "kinetic-pulse",
  "segments": [[0, 12]],
  "scenes": [
    {"kind":"type","start":1,"end":4,"headline":"A strong edit","items":["ONE IDEA","REAL PAYOFF"],"reveal_at":[0.2,1.3]},
    {"kind":"cascade","start":4.5,"end":9,"headline":"Build the story","items":["Hook","Context","Payoff"],"reveal_at":[0.1,1.2,2.8],"palette":"ice"},
    {"kind":"shards","start":9.5,"end":12,"headline":"MAKE IT LAND.","items":["One clear idea"],"reveal_at":[1.0],"palette":"ember"}
  ]
}
```

Use `custom_assets` at the plan root for authorized local JPEG/PNG/WebP cutouts, then refer to IDs in `objects`. The paper asset library is available but may not fit a tech montage. Generate or provide an original relevant image when needed; avoid gratuitous random decoration. The native renderer adapts labels and text to frame size; use short text and check every final cut visually. It does not inspect faces or understand transcript meaning by itself.

## Optional genuine 3D clip

The optional [3D motion library](motion3d.md) includes reusable editable source effects. Customize the title, colors, device contents, object or camera to the precise spoken meaning, render one silent native vertical clip, and inspect it before inserting. Do not simply show demo labels or fictional metrics as if they were facts. No copyrighted music, no network fetching in this step.

```json
{"kind":"motion_insert","start":5,"end":8,"clip":"my-custom-vertical-animation.mp4","clip_start":0}
```

The file must already exist locally, have portrait 9:16 display aspect, no audio or subtitle stream, and sufficient duration. ReelVariants trims exact frame count, keeps the original narration and applies captions from the reviewed source plan. It neither fetches a clip nor renders the optional browser scene automatically without an authored plan.

## Render and review

Use the same Studio entry point; `source_has_visible_captions:false` required for full-frame inserts, and existing selectable subtitles must not be dropped. Choose a unique export folder.

```sh
uv run --no-project --with pillow python scripts/documentary.py PLAN --out NEW_FOLDER --dry-run
uv run --no-project --with pillow python scripts/documentary.py PLAN --out NEW_FOLDER --art-width 540
```

The sample gallery shows an actual silent five-scene preview. The full engine can mix Kinetic, Paper and Expert variants and verify dimensions, frame duration, decode, narration and caption policy. Inspect transitions, glyph sizing, subject relevance and audio sync, and fix weak frames. No visual-quality claim or promise of viral performance is inferred from test passage alone.
