# Studio Collection 02: Expert Motion

`expert-interface` is a portrait-native motion-graphics template for explainers and creator talking-head edits. Real silent gallery MP4/poster are rendered from this engine. It adds six reusable original, animated scene types. Alternate source footage with full-screen graphics; don't replace a person unnecessarily. It is not an automatic clone of a creator's edit or a photorealistic VFX engine.

## Scene vocabulary

| kind | Choose when the speech describes | Fields |
| --- | --- | --- |
| interface | search, a result, choosing features | `query` (<=44 chars), 2-3 `items` |
| workflow | steps or a system | 3-4 ordered `items` |
| comparison | a true contrast or before/after | exactly 2 `items` |
| metric | a verified number expressed in the source | numeric `value`, `unit`, no items |
| funnel | selection from broad to narrow | 3 `items`, logical order |
| device | a digital product action and visible consequence | exactly 3 `items`: screen title, action, result |

Optional `reveal_at` lists item entrance times in seconds relative to the scene start (same length as items, ordered and within the scene). Align those times to actual words; without anchors the engine uses staggered defaults. For comparison, optional `objects` contains two local image IDs; for device, three local thumbnail IDs. Register user-owned screenshots or frames using the existing `custom_assets` map. Use relevant images to show the actual change before relying on text. No external asset search or download.

All scenes use an actual `headline` (<=60 characters), optional `eyebrow` (<=24) and `detail` (<=80), output-relative `start` and `end` as in Paper Documentary. `items` labels <=42 chars, preferably short enough to read at phone size. The interface and device are illustrative software graphics, never evidence that a service has performed an action; if a real screen is required, use a verified local screen recording rather than a mockup. Do not show made-up rankings, growth, percentages, results or real logos. A metric displays only the supplied verified value; decorative rings are not data.

## Edit based on the spoken story

1. Review the source video and actual word timestamps. Use `edit-review.json` for candidate stutters/restarts, but preserve rhetorical repetition and qualifications. Lock the reviewed cuts before timing graphics.
2. For the first 3 seconds identify the exact source phrase, viewer question and where it is answered. Draft three different truthful openings if making variants. Do not add a generic title bumper.
3. For each insert record the source phrase and final output time. Match layouts to meaning: show a process becoming complete, a result arriving or a genuine comparison. Leave the face visible at conviction/reaction points. Do not restate the full subtitle as a graphic. Use the actual language throughout.
4. Render a low-resolution pass and inspect beginning, motion midpoint, landing, exit, subtitle-safe area and source-voice timing. Only then render the final resolution. Difficult text lengths require shortening rather than squeezing unreadable type.
5. If a suitable authorized local reference is provided, compare shots, transition frame strips and pacing in the actual video. Borrow general editorial mechanisms, never copy proprietary footage, audio, logos, exact creative compositions or a creator's identity. Keep all references private.

## Example

This is a fictional editing walkthrough, not a template of factual claims:

```json
{
  "source": "my-recording.mp4",
  "source_has_visible_captions": false,
  "width": 1080,
  "height": 1920,
  "fps": 30,
  "framing": "smart",
  "variants": [{
    "name": "expert-explainer",
    "hypothesis": "A clear explanation becomes visual at each key point.",
    "segments": [[0, 15]],
    "template": "expert-interface",
    "scenes": [
      {"kind":"interface","start":2,"end":5,"headline":"Find key moments","query":"Best take","items":["Hook","Payoff"]},
      {"kind":"workflow","start":6,"end":9,"headline":"Three steps","items":["Record","Review","Export"]},
      {"kind":"device","start":11,"end":14,"headline":"The result","items":["Clip library","Export","Saved"]}
    ]
  }]
}
```

Use the existing `scripts/documentary.py` Studio entry point. Expert scenes require >=1 second, ordered and non-overlapping. Full screen inserts require actual captions to be absent, just as Paper Documentary does. Render mixed Paper and Expert variants in the same batch; existing Paper schema is unchanged. Expert scenes use the original narration and no added paper sounds. Only add verified captions, after the composite.

No new mandatory tool or package is required: Pillow and FFmpeg, with system Unicode fonts. Any more complex custom HyperFrames or Remotion composition is optional, tested separately, and not advertised as a shipped template.

## Research sources and decisions

- [Herk Edit Kit](https://github.com/nateherkai/herk-edit-kit/tree/10511e5af86fc47756ea89803b397422e2d89284): `short-form-edit`, `cut-mistakes`, `hyperframes-video-beats` and its style-library guidance. Its draft horizontal card library is **not** bundled or marketed as 406 production-ready vertical templates. Its review-first cuts and narration-driven visual beats inspired independent Python code and these original portrait graphics. No third-party card code, brand files, video, sound, fonts or soundtrack was copied.
- Official HyperFrames and Remotion are optional editors for bespoke graphic sequences. The paid reverse/style-sampling services are not required by ReelVariants.
