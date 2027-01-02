# Smart clipping: one source, distinct short clips

This path is for explicit long-video highlights, not a promise of high-end motion graphics. Choose a Studio template separately when the user wants creative montage.

## 1. Open the source

For local files use the original directly unless the user wants a managed temporary copy. For URL-based jobs see [managed source handling](jobs.md). Use the returned source_path, output directory and job ID. Keep the original local recordings intact.

## 2. Recognize speech and suggest moments

Optional local word-timed transcription (the first use downloads a speech model; no paid API):

```sh
uv run --no-project --with faster-whisper python scripts/transcribe.py SOURCE --out words.json --model tiny --language auto
```

Tiny is a quick first pass on weaker computers. Use base or small if names or languages are inaccurate; use the actual language, e.g. `--language ru` or `kk`, if automatic detection is wrong. Always inspect the result. If the user already has verified word timings, provide those instead. Accepts `{"language":"ru","words":[{"text":"Привет","start":1.0,"end":1.4}]}` and Clipper-style w/s/e word objects. The model reads only local audio, not remote media. Silent footage requires visual/speech-free analysis or an authorized matching transcript, not fabricated speech.

```sh
python scripts/speech_moments.py SOURCE --words words.json --out NEW_ANALYSIS --count 3 --target 30 --min-duration 20 --max-duration 40
```

For a managed job add `--provenance PATH_TO_JOB_JSON`. The new analysis folder contains a complete readable transcript, a review-only edit-review.json (Unicode-aware repeated words and adjacent possible retakes/restarts), a shortlist (ranked by natural endpoints, duration and speech density), recommended non-overlapping windows and a draft basic `plan.json`. If it cannot find three complete windows, it returns fewer rather than duplicates. No replay/popularity metrics are inferred.

Read the full transcript and the actual frames/voice around suggested moments. Inspect edit-review.json against the audio; never mechanically approve those ranges. Intentional repetition is not a mistake; overlapping words and intervening context must be preserved. The agent should select a complete hook, sufficient context and satisfying payoff, replace generic hypotheses with observed evidence, trim only genuinely unnecessary pauses and use whole-word boundaries. The shortlist is a structural aid, not an automatic measure of humor or editorial quality. Apply [editorial retention](editorial-retention.md) to each candidate: choose a truthful, topic-specific opening and resolve its promise using the actual source. For manual ratings see [highlight selection](youtube.md). For existing visible/embedded captions, preserve them; add actual reviewed source-time cues only when the source has no subtitles, and use the original or requested language.

## 3. Render and inspect

```sh
uv run --no-project --with opencv-python-headless python scripts/reelvariants.py NEW_ANALYSIS/plan.json --out NEW_EXPORTS
```

Use the managed job's output path if applicable. For Studio add Pillow and author scene plans using the selected actual template. Shot-aware `smart` framing uses the small bundled YuNet model when OpenCV is available. It chooses a stable crop within each camera shot, preserving full context for distant faces/slides with a blurred background. It does not infer the current speaker; review ambiguous groups and add explicit focus. No automatic caption insertion if the source is uninspected. The report tells you which framing path happened. Verify actual duration, crop, audio and decode, then offer user the clips. Managed source cleanup is after user approval only.


For a Windows machine with cached packages, the verified offline runtime command is:
```sh
uv run --offline --no-project --with faster-whisper --with av==19.1.0 --with opencv-python-headless==4.14.0.94 --with pillow python SCRIPT.py ...
```
Use this only if those packages are available in your uv cache; otherwise use the isolated commands above. ASR model weights cache separately.
## Provenance

Inspired by the MIT-licensed [Claude Clipping Tool](https://github.com/Plextrang/Claude-Video-Clipper) (sentence-boundary cuts, face-aware camera shots and link ingestion). The implementation uses ReelVariants' existing plans and permission boundaries; its original model license and Clipper license notice are included. No outside audio or video examples are bundled.