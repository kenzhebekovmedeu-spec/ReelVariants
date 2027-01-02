# Plan format

A UTF-8 JSON object. `source` is the path to one existing local video relative to the plan file, or an explicit absolute local path. All segment times are measured in seconds from its start, inclusive start/exclusive end. The source must be a normal local MP4/MOV/MKV/WebM, not a playlist or URL.

```json
{
  "source": "my-video.mp4",
  "width": 1080,
  "height": 1920,
  "fps": 30,
  "framing": "auto",
  "variants": [
    {"name": "question", "hypothesis": "An intriguing question leads into the explanation.", "segments": [[4, 7], [12, 18], [30, 33]]},
    {"name": "result-first", "hypothesis": "Showing the result first holds attention.", "segments": [[30, 33], [8, 12], [18, 23]]}
  ]
}
```

- `framing`: `fit` (intentional padding; auto is the full-height default) , `crop` (fixed-center fill) or `blur` (full-height blurred background). See [framing and captions](framing-captions.md). Sizes must be positive even numbers, max 2160 × 3840. FPS must be 24, 25, 30, 50 or 60.
- Variant names use ASCII letters, numbers, underscores or hyphens. Every variant must have a unique name and sequence of intervals, a nonempty hypothesis, and between 1 and 20 valid intervals. The rendered length is limited to 180 seconds per variant.
- Source audio, if present, is cut with the video, not replaced. Otherwise outputs are silent. Avoid rearranging a continuous speech or music track into incoherent cuts; inspect the result. No music or other media is fetched.
- Outputs never overwrite the originals or an existing output file. Use a new output folder for each batch.
- Commands: `python scripts/reelvariants.py plan.json --out exports --dry-run` then rerun without `--dry-run`. Adjust the script path for your installation.

## Creative style fields (v0.6)

Add a named `style`, optional `style_intensity`, `graphics` and `sound_design` to a variant. See the complete [style library and JSON example](styles.md). The styled renderer expects 9:16. Unlike source-time speech caption cues, graphic cues are output/edit-relative. Plain existing plans remain valid; no extra audio is added unless requested in the plan.

For long speech highlights, framing "smart" uses shot-wise face-aware framing with optional OpenCV; see framing-captions.md. Existing modes remain unchanged.
