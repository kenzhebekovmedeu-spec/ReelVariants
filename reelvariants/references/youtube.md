# YouTube links and clip selection

This workflow supports YouTube watch, Shorts, live and youtu.be links, without scraping or downloading arbitrary videos. Suitable for owners or editors working with authorized creator footage.

1. Run `python scripts/youtube_sources.py inspect URL` to fetch the public title and creator name through YouTube oEmbed (metadata only). If unavailable, inspect the watch page in a supported browser. Then run `python scripts/youtube_sources.py resolve "https://www.youtube.com/watch?v=VIDEO_ID"`. If the source is registered, the tool gives its local file path.
2. If not registered, find the actual authorized master in the user's selected folder or obtain the creator's own upload using [YouTube Studio's download feature](https://support.google.com/youtube/answer/56100) when the user has access and authorizes the download. If that isn't available, ask the user for an authorized copy. Do not download protected music from external sources, bypass account or platform restrictions, extract cookies, or assume a public video is licensed for reuse. A URL alone does not provide an edit-ready file or permission.
3. Run `python scripts/youtube_sources.py register URL --file "/path/to/source.mp4"`. The small local registry is stored outside the repository, in `~/.reelvariants/sources.json`. No credentials or videos are uploaded. Future jobs can use the same link alone.
4. Open the canonical YouTube watch link via a supported browser where available to inspect visible title, chapters and replay hints. Obtain the creator name and source URL without assuming a license from public availability. For local footage, run `python scripts/review.py /path/to/source.mp4 --out review --count 48` to produce timestamped sample frames across the complete video. Review candidate neighborhoods at higher frequency and watch their start and end. Use an available local transcription tool or authorized captions; do not install a model, invoke a paid service or send video/transcripts externally without permission. Watch the source, review its transcript if available, and identify self-contained moments. If the visible YouTube player has a most-replayed chart, treat it as an optional replay signal, not a count of views. No chart: leave replay null. Do not invent analytics or ratings based on missing footage. Use source-local timestamps and verify alignment with the original.
5. Produce a candidate JSON. Rate the hook, context and payoff from 0–5 after inspection; include one short piece of observed evidence and a hypothesis per candidate. A replay score is optional and requires a note about the actual visible signal. The script ranks these editorial scores and selects low-overlap clips, not viral predictions.

## Editorial templates
- cold-open: a surprising first moment, enough context, then the payoff.
- story: complete miniature story with setup, escalation, and outcome.
- reaction: include the relevant stimulus and the reaction, preserving what actually happened.
- explanation: a question or challenge, its useful answer, and a clear conclusion.
- result-first: choose a self-contained result/explanation clip; for complex reordering use the main edit-plan format instead.

## Candidate example
```json
{
  "source": "https://www.youtube.com/watch?v=abcdefghijk",
  "author": "Creator name verified on YouTube",
  "permission_note": "Creator-provided original; confirm reuse rights",
  "candidates": [
    {"start": 15, "end": 43, "template": "explanation", "hook": 5, "context": 4, "payoff": 5,
     "evidence": "Describe the actual observed speech or event here.",
     "hypothesis": "A question answered in under 30 seconds.",
     "replay": null},
    {"start": 80, "end": 103, "template": "reaction", "hook": 4, "context": 4, "payoff": 5,
     "evidence": "Describe the actual observed reaction here.",
     "hypothesis": "A self-contained unexpected reaction.",
     "replay": null}
  ]
}
```
Example IDs and intervals are illustrative, not evidence of a real video.

```sh
python scripts/highlights.py candidates.json --out plan.json --count 3
python scripts/reelvariants.py plan.json --out exports --dry-run
python scripts/reelvariants.py plan.json --out exports
```

If fewer clips meet duration and overlap requirements, return fewer, not filler. The report retains source URL, author, permission note and editorial evidence when provided. The renderer supports auto full-height cropping, explicit focus points, intentional fit or blurred background. For dynamic edits set optional candidate segments (each cut inside the reviewed start/end, without overlapping footage) and focus_points (one per cut). For a funny goal set goal to funny and rate humor 0–5 with humor_evidence from actual review. For caption language and duplicate avoidance see framing-captions.md. This is not continuous face tracking or automatic word-level transcription. Review every result before posting. Never publish automatically.
