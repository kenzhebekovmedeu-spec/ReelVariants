# Lucid Voice Motion — one narration, a whole visual reel

This is the **default** when a user supplies only an audio recording. Do not ask for a separate video or reference, and do not make a still image with subtitles. Build a full semantic scene plan, render the original voice, and check the actual result. The coding agent selects content; the deterministic renderer does not claim to understand speech independently.

## 1. Prepare and review
```sh
uv run --no-project --with faster-whisper python scripts/voiceover.py prepare narration.wav --out NEW_ANALYSIS --model base
```
Input WAV/MP3/M4A/AAC/FLAC/OGG/Opus/WMA, local file only. The analysis folder contains local ASR timestamps, phrase candidates and `words.json`. Optional first model download; no paid API. On weak hardware choose cached tiny, but correct errors by reviewing actual speech. Use requested language if known. Do not invent transcript words. If ASR is unavailable, use a reviewed user-supplied word-timed JSON file instead. No audio from external sites or music downloads.

## 2. Author scenes without asking the user
- Read the complete reviewed transcript. Use [editorial retention](editorial-retention.md) to map the real curiosity, evidence and payoff into the visual plan without rewriting the supplied voice. Plan a distinct scene when meaning changes, not one generic title for every sentence. Prefer original relevant objects, visual evidence, local screenshots if available/authorized, semantic icons, and graphic motion. Use the native library first; if a subject needs a specific person, object or place, use an original meaningful illustration or authorized local material. Do not pretend illustrative UI is real software footage or create false metrics.
- Match word times and visual actions, with short deliberate scenes (roughly 1–4 s). Use one coherent visual palette, smooth perspective motion, restrained soft shadows, contrasting blue/dark moments and clear visual hierarchy. Show actual relationships, not decorative stock animations.
- Every frame of the voiceover must be covered. No blank black placeholders or unrelated avatar. Preserve the supplied full narration by default. Ask only if speech or source is missing/inaudible or user wants substantially different cuts. If multiple edits were requested, author distinct visual plans for the same reviewed voice.
- Highlight the actual active word in short caption groups automatically. The bundled fonts cover Kazakh, Russian and Latin; no duplicate captions or invented translation. Use source language. Keep captions in the lower safe area, and keep visual objects clear of them.

## 3. Scene vocabulary

Times are seconds relative to the **whole** audio. Every scene begins exactly at the previous scene's end and ends with the narration; minimum 0.65s. `headline`, `detail` and `items` describe actual spoken meaning. `tone` light/deep/warm; `accent` blue/teal/amber/violet. `reveal_at` optional scene-local seconds, one per item.

| Kind | Native content |
| --- | --- |
| checklist | 2–5 actual process/list items, independently animated dimensional icon rows; staggered word-time reveals |
| device | 1–3 meaningful UI rows on a projected original phone-like panel |
| contrast | 2 compared states, with relevant icons or two local original images |
| message | 1–2 labels of an illustrative message/notification, not a false real quote |
| object | 0–2 labels, one semantic symbol or local artwork, projected dimensional panel |
| swatches | 0–3 brief labels; a pivoting swatch fan, only when color/design is relevant |
| type | bold readable title and 1–3 timed short phrase beats |
| timeline | 2–4 track labels, real speech RMS, scene intervals, words and moving playhead |
| motion_insert | previously rendered, customized authorized local **silent 9:16** clip, active-word caption overlay |

Built-in semantic symbols: mic, play, frame, cut, chat, type, palette, phone, monitor, check, folder, book, globe, pin, chart, camera, idea, question, clock. Use `symbols:["idea"]`, for example. Use `objects:["id"]` with local custom asset IDs at the plan root if an illustration helps.

```json
{
  "source":"narration.wav",
  "words":"reviewed-words.json",
  "transcript_reviewed":true,
  "width":1080,"height":1920,"fps":24,
  "variants":[{
    "name":"voice-reel",
    "template":"lucid-voice",
    "scenes":[
      {"kind":"object","start":0,"end":3,"headline":"One good idea","symbols":["idea"],"items":["Focus"]},
      {"kind":"device","start":3,"end":6,"headline":"Build the story","items":["Hook","Context","Payoff"],"reveal_at":[0.1,1,2]},
      {"kind":"type","start":6,"end":8,"headline":"Make it clear","items":["One memorable message"]}
    ]
  }]
}
```
This is an illustrative structure for an eight-second voice only; never reuse these words in an unrelated recording. A real plan must match its exact input duration and all actual phrases. For an adapted optional 3D insert use `{"kind":"motion_insert","start":3,"end":6,"clip":"my-original-silent-portrait.mp4","clip_start":0,"tone":"deep"}` and inspect caption contrast.

For checklist scenes, allow at least 0.22 s between entries and 0.24 s to settle. Variant-level `sound_design` is `checklist` by default, `accents` to include other visibly timed reveals, or `off` for clean narration. An original quiet nonmusical cue layer is mixed only when events exist; its WAV and frame-aligned cue report remain separate. See [production tools](production.md) for visual asset audition, cover comparisons and portable editable plan bundles.

## 4. Render and inspect
```sh
uv run --no-project --with pillow python scripts/voiceover.py render PLAN --out NEW_EXPORT --dry-run
uv run --no-project --with pillow python scripts/voiceover.py render PLAN --out NEW_EXPORT --art-width 720
```
Use 540 for previews on weaker PCs; 1080 is supported for final output. The engine checks all frames, audio duration, native portrait dimensions, full decode and plan coverage; also inspect actual scenes, transitions, motion and caption timing. Fix weak shots. No extra software subscription, no external music, no source modification. The original demo is in `../../examples/lucid-demo/` (synthetic Russian speech, not a recording of the user).
