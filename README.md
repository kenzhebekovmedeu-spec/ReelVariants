# ReelVariants

**One source video. Three genuinely different creative Reels.** ReelVariants is a local, open-source editing helper and Agent Skill for creators who want to turn their own recordings into complete short-form videos instead of manually selecting templates, reference clips and audio assets.

## What's new in v0.6

Seven built-in original motion styles: **Expert Motion**, **Kinetic Motion**, **Paper Documentary**, **Premium Commercial**, **Dynamic Entertainment**, **Cinematic Storytelling**, and **Visual Explainer**. In addition to meaningful edits, the local renderer now supports:

- Original animated typography, editorial cards, geometric visual explainers and full-frame graphic inserts.
- Style-specific color/lighting treatment, controlled cut-level punch-ins and a recommendation tool based on the type of footage.
- Optional original, locally synthesized sound accents and quiet ambient bed; no soundtrack download.
- Timestamped visual review and optional silence detection for candidate cuts. The agent must verify actual speech, context, and highlights.
- Default 9:16 full-height auto crop, bounded motion-focused crop and reviewed focus points; a blurred-background fallback when important subjects cannot fit.
- Reviewed localized caption cues with duplicate-caption safeguards. Source audio is preserved; added sound is optional.
- Plan validation, verified MP4 resolution/duration/FPS/audio, separate exports and no overwriting.

The agent reviews the source, decides which scenes and words matter and selects three suitable styles. The native renderer validates its structured plan and creates the actual videos. It requires Python and FFmpeg only, no API key, GPU or additional subscription. Your coding agent may have its own usage limits. The native implementation does not predict virality, autonomously understand dialogue without an agent/transcript, track faces continuously, generate photoreal 3D assets, or replace an entire production editor.

## Install as a Codex skill

Copy the entire `reelvariants/` directory (including SKILL.md, scripts and references) into your project's `.agents/skills/` or Codex personal skill directory. Other compatible agents can install it through their Agent Skills workflow.

Attach or point the agent at your own local footage and ask:

> $reelvariants Make three different Reels, up to 60 seconds each, with relevant motion graphics. Keep the important parts of my speech, remove filler, and render the MP4s.

The agent uses the [style library](reelvariants/references/styles.md) and [plan format](reelvariants/references/plan.md), as well as [framing and captions](reelvariants/references/framing-captions.md). Final deliverables default to a dedicated Desktop/ReelVariants Exports folder. No social posting, paid generation, external reference download or upload is required.

## CLI quick start

Requirements: Python 3.10+, FFmpeg with libass and libx264, and ffprobe on PATH. No Python dependencies.

```sh
python examples/make_demo.py
python reelvariants/scripts/styles.py
python reelvariants/scripts/styles.py --recommend talking-head
python reelvariants/scripts/reelvariants.py examples/style-plan.json --out demo/style-exports --dry-run
python reelvariants/scripts/reelvariants.py examples/style-plan.json --out demo/style-exports
```

The included example uses a synthetic video made locally, not anyone else's content. To work with your own footage, write a new plan in a dedicated folder and set the local `source` path, reviewed cut times, and editorial graphics. To inspect a long local source:

```sh
python reelvariants/scripts/review.py my-video.mp4 --out my-review --count 36 --scan-silence
```

Visual samples and quiet gaps are suggestions, not semantic editing decisions. Do not commit private footage, credentials, or exported content.

## Optional advanced source-link workflow

Local footage is the primary workflow. Earlier optional [YouTube metadata and highlights](reelvariants/references/youtube.md), [source permissions](reelvariants/references/rights.md) and [managed import/cleanup](reelvariants/references/jobs.md) remain for explicit authorized use. No access-restriction bypass or protected music fetching. The managed cleanup can send only its verified temporary downloaded copy to Trash after approval, not user originals.

## Test

```sh
python -m unittest discover -s tests -v
```

Tests exercise invalid input, seven templates, audio mixing, silence detection, framing, subtitle guards, real FFmpeg renders and no-overwrite behavior using synthetic footage.

Issues and focused pull requests are welcome. Please use footage you own or have permission to edit and publish.

License: MIT.
