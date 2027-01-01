# ReelVariants

**One source video. Multiple meaningful short-form edits.** ReelVariants is a local, open-source editing helper and Agent Skill for creators who want to test different hooks and stories from footage they own.

The coding agent or creator chooses the excerpts and creative hypotheses; the included deterministic FFmpeg renderer validates the edit plan and produces separate MP4 drafts with a JSON report. The local renderer requires no API keys, subscriptions or GPU. Your chosen coding agent may have its own usage limits. No automatic posting.

## What works in v0.5
- Multiple deliberate edit sequences from a single local source video.
- Vertical 9:16 full-height auto crop by default; stable border detection, bounded motion-focused crop, reviewed per-cut focus points, optional intentional fit or blurred-background fallback.
- Localized reviewed caption cues with duplicate-caption safeguards (see [framing and caption workflow](reelvariants/references/framing-captions.md)).
- Source audio preserved with each cut (or silent video when the source has no audio).
- Dry-run validation of source, ranges, distinct sequences, and output settings.
- Verification of output duration, resolution, FPS and audio-track presence.
- Originals untouched; no overwriting existing exports.

It does **not** automatically predict viral moments, generate voiceovers or music, track subjects, verify creative originality, or guarantee platform reach. It does not try to disguise identical content. A human/agent must inspect the footage and select meaningful edit alternatives.

## YouTube highlight workflow

Paste a YouTube link into the agent. Public title and creator metadata can be read through YouTube oEmbed without an API key. Resolve it to the creator's authorized local original or official YouTube Studio export. Register it once; future runs can refer to the link. The local review script samples timestamped frames across the source; the agent reviews the actual footage and available captions, creates candidate clips with transparent hook/context/payoff ratings, and runs a deterministic ranker to produce up to three low-overlap short-form edits. A replay signal is optional, never fabricated.

See [YouTube link and highlight workflow](reelvariants/references/youtube.md). For authorized YouTube downloads, the optional managed jobs workflow uses yt-dlp, keeps outputs in a separate desktop folder, and sends only its verified working copy to the Recycle Bin after approval. See [managed import and cleanup](reelvariants/references/jobs.md). It does not bypass access restrictions, download protected music, or promise views.

## License checks and standing channel grants

The optional rights checker inspects public license metadata without downloading media, using the YouTube Data API when configured or yt-dlp metadata otherwise. Verified channel-wide permissions can be stored locally with the evidence link and expiry. See [permission workflow](reelvariants/references/rights.md). Reuse and download permission are distinct; no universal authorization.

## Requirements
Python 3.10+ and FFmpeg (including ffprobe and libx264) on PATH. No Python dependencies.

## Quick start
```sh
python examples/make_demo.py
python reelvariants/scripts/reelvariants.py examples/plan.json --out demo/exports --dry-run
python reelvariants/scripts/reelvariants.py examples/plan.json --out demo/exports
```

For your own footage, copy the example plan into a separate working folder, set `source` to your video, and choose the clips. See [plan format](reelvariants/references/plan.md). Do not commit personal videos, credentials, or exported content.

## Install as a Codex skill
Copy the entire `reelvariants/` directory (including SKILL.md, scripts and references) into your project's `.agents/skills/` directory, or your personal `~/.agents/skills/` directory. In Codex ask: **$reelvariants Create three different short-form edits from this video.** In other compatible agents, install the folder as an Agent Skill through the agent's supported workflow. The renderer also works without an AI agent.

## Test
```sh
python -m unittest discover -s tests -v
```
The tests generate tiny synthetic clips and confirm rendering, invalid-range rejection and no-overwrite behavior. No real footage is included.

## Roadmap
- Optional timestamped transcripts and visual review sheets.
- Caption and alternate intro/outro support.
- A/B comparison report with creative notes.

Issues and focused pull requests are welcome. Please use footage you own or have permission to edit and publish.

License: MIT.
