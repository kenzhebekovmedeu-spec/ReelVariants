# ReelVariants

**One recording. Multiple distinct edits. Choose an actual montage before rendering.**

ReelVariants is an open-source local editing toolkit and Agent Skill. Give it your own footage or an authorized source link; the agent reviews the speech, proposes real rendered templates, follows your selection and assembles different short-form edits. It preserves narration, cuts filler, fills a vertical canvas and exports checked MP4s. No second paid service is required.

## v0.14 - Native production toolkit

Five complementary production workflows now run locally: B-roll audition with real contact sheets, a new staggered checklist animation for Lucid, quiet frame-aligned nonmusical sound accents (with a separate WAV), controlled same-headline/same-frame cover color variants, and a portable editable JSON project with referenced media and hashes. These helpers use the existing Pillow/FFmpeg stack, not extra subscriptions or external skill installs. They support the agent's judgment, rather than promising automated taste or a native NLE project. [Production workflow and commands](reelvariants/references/production.md).

## v0.13 - Voiceover-first Lucid Motion, typography and color

**One voice recording, a complete visual reel.** Lucid Voice Motion is the audio-only default in the Agent Skill. It builds meaningful visual scenes across the entire narration from reviewed local word timestamps, original icons and dimensional cards, actual speech waveform and edit timeline, with active-word highlighting. The coding agent authors the semantic plan; the renderer refuses gaps, fake unreviewed transcripts and duplicated variants. Eight native scene kinds plus optional already-rendered silent vertical animation inserts. No source video, paid plugin, or mandatory soundtrack required.

| Lucid Voice Motion |
| --- |
| ![Lucid real cover](reelvariants/assets/previews/covers/lucid-voice.jpg) |
| [Watch the audio-only demo (original synthetic Russian narration)](reelvariants/assets/previews/lucid-voice.mp4) |

- Five open-font families, ten licensed static weights, with verified Russian and Kazakh glyphs. Same bundled fonts work across Pillow scenes and local libass captions, no OS font install.
- Six adjustable SDR grades plus Original, applied to source footage **before** graphics/subtitles, with manual brightness, warmth and saturation controls. The old default remains an unchanged source unless an explicit grade is selected; choose after inspecting the footage.
- Six complete selectable montage styles and 25 separate motion inserts (31 real-frame covers).

[Voiceover workflow](reelvariants/references/voiceover.md) · [Typography and color](reelvariants/references/looks.md) · [Font specimens](reelvariants/assets/fonts/specimen.jpg)

## v0.12 - Kinetic Pulse

A fifth complete Studio montage style: original, punchy typography, independently projected 3D objects/rings, moving depth planes, contrasting visual sequences and animated faceted shards, with three color palettes. Five native scene types run locally on the same Pillow/FFmpeg engine; a sixth type accepts an already rendered, checked silent portrait motion insert (including a customized scene from the optional 3D library). Narration remains separate, and the agent authors meaningful, phrase-timed scenes from the actual source rather than automatically applying one filter.

| Kinetic Pulse |
| --- |
| ![Kinetic Pulse real cover](reelvariants/assets/previews/covers/kinetic-pulse.jpg) |
| [Watch the rendered 17-second silent sample](reelvariants/assets/previews/kinetic-pulse.mp4) |

[Read the scene schema](reelvariants/references/kinetic-motion.md). The selectable gallery now has five complete edit styles and 25 motion inserts (30 cards). The light native renderer works without the optional browser or a paid model.

## v0.11 - Picture-first template library

See all 29 real-frame covers before editing, with four complete Studio templates and 25 separate reusable motion inserts. Every cover is built from actual rendered frames; enlarged details are explicitly marked, not AI-generated marketing mockups. Open the offline gallery to filter by Studio, motion inserts, 9:16, 16:9 or WebGL, search names/IDs, play the four genuine MP4 previews and copy the selected template IDs into your agent chat.

| Archive Journey | Editorial Cutout | Field Dossier | Expert Interface |
| --- | --- | --- | --- |
| ![Archive Journey](reelvariants/assets/previews/covers/paper-archive.jpg) | ![Editorial Cutout](reelvariants/assets/previews/covers/paper-editorial.jpg) | ![Field Dossier](reelvariants/assets/previews/covers/paper-dossier.jpg) | ![Expert Interface](reelvariants/assets/previews/covers/expert-interface.jpg) |

| Glass Shard Title (portrait) | Gallery Tunnel (portrait) | Device Dive |
| --- | --- | --- |
| ![Glass Shard](reelvariants/assets/motion3d/covers/glass-shard-title-portrait.jpg) | ![Gallery Tunnel](reelvariants/assets/motion3d/covers/gallery-tunnel-portrait.jpg) | ![Device Dive](reelvariants/assets/motion3d/covers/parallax-device-dive.jpg) |

[Browse all 25 motion covers](reelvariants/assets/motion3d/covers/).

```sh
python reelvariants/scripts/documentary_templates.py --gallery my-template-gallery --lang en
```

Open `my-template-gallery/index.html`. No extra network or runtime installation is needed to browse/select. To update an already installed optional 3D library without reinstalling its dependencies:

```sh
python reelvariants/scripts/motion3d.py --refresh-gallery "PATH_TO_LIBRARY"
```

The 25 motion inserts remain source animations rather than complete montage styles. Cover art shows only observed output; demo interface numbers are fictional.

## v0.10 - Optional 3D Motion Library

Install 25 editable and browser-verified motion source variants, including 10 native portrait examples and 13 WebGL variants. The optional pack covers 3D camera fly-throughs, glass shards and refraction, rotating cards, code extrusions, device dives, particles and perspective transitions. Source from the pinned official HyperFrames registry, with independent portrait adaptations and actual preview frames. No extra subscription is required; the default Studio engine still has no browser dependency.

```sh
python reelvariants/scripts/motion3d.py --install
```

Select through the local gallery, then render the actual customized scene with the included silent renderer or your compatible editor. These are reusable inserts, not 25 additional complete montage styles. [Motion3D guide](reelvariants/references/motion3d.md).

## v0.9 - Expert Motion + editorial review

| Expert Motion / Interface |
| --- |
| ![Original digital motion preview](reelvariants/assets/previews/expert-interface.jpg) |
| [Watch actual MP4](reelvariants/assets/previews/expert-interface.mp4) |

- Fourth ready Studio template: six original portrait-native scenes (interactive-style search, connected steps, comparison, verified count-up, funnel and dimensional device with an animated outcome).
- Select it alongside the three existing Paper Documentary templates, or mix both families in a batch. Same local renderer, no additional subscription or GPU.
- Review-only multilingual repeat/restart/adjacent-retake candidates are included in the speech analysis report. Keep intentional emphasis and preserve context; nothing is automatically deleted.
- Inspired by [Herk Edit Kit](https://github.com/nateherkai/herk-edit-kit) editorial and visual-beat workflows. The draft horizontal card catalog is not bundled or falsely advertised as finished portrait templates.

Read the [Expert Motion guide](reelvariants/references/expert-motion.md) for the scene vocabulary and editorial review.

## v0.8 — Smart Clipping

- **Link or local source:** one managed entry point for registered local sources, authorized YouTube downloads and direct HTTPS video files. Approved exports remain separate and cleanup still requires approval.
- **Word-timed multilingual speech:** optional local faster-whisper (CPU INT8). The shortlist uses complete sentence/pause boundaries, ranks structural editability, and chooses disjoint moments without inventing popularity data. The agent reviews the full transcript and footage for meaning and payoff.
- **Shot-aware vertical reframe:** optional OpenCV YuNet detects faces independently in each camera shot, with stable median framing. Wide groups and slides can retain full context over a blurred background; explicit focus and motion fallback remain available.
- No paid API keys. The first local speech model download and OpenCV install are optional; the previous Studio workflow still works without either. Review multilingual transcription accuracy.
- Inspired by [Claude Clipping Tool](https://github.com/Plextrang/Claude-Video-Clipper); its MIT attribution and the bundled YuNet model license are included. No Clipper sound effects, music or private reference footage are bundled.

See the [smart clipping guide](reelvariants/references/smart-clipping.md) for the source-to-clip workflow.

## v0.7 — Studio Collection 01: Paper Documentary

We rebuilt the visual path instead of calling basic color/ASS presets "templates." The first Studio collection contains three independently staged visual approaches:

| Archive Journey | Editorial Cutout | Field Dossier |
| --- | --- | --- |
| ![Original archive journey](reelvariants/assets/previews/paper-archive.jpg) | ![Original editorial cutout](reelvariants/assets/previews/paper-editorial.jpg) | ![Original field dossier](reelvariants/assets/previews/paper-dossier.jpg) |
| [Watch actual MP4](reelvariants/assets/previews/paper-archive.mp4) | [Watch actual MP4](reelvariants/assets/previews/paper-editorial.mp4) | [Watch actual MP4](reelvariants/assets/previews/paper-dossier.mp4) |
| Layered landscape, archival collage and independently moving planes/objects. | Bold magazine typography and striking photo cutouts. | Cartographic grids, evidence montage and route traces. |

- **Choose before rendering:** local gallery with real MP4 previews, copyable template IDs and a visual asset catalog; support for explicitly automatic selection.
- **24 bundled original cutout assets** plus seven reusable scene arrangements, independent masks/layers, staggered motion, paper texture and transitions. Add original/authorized local artwork when the subject needs it; no external music or reference videos are fetched.
- **Visual narration:** replace the talking head with real full-frame animated scenes timed to phrases, then return when appropriate. Original voice remains; optionally add quiet nonmusical paper rustles and accurate localized captions.
- The agent determines the meaning, edit and asset choices. The renderer deterministically renders the authored scene plan; it does not automatically understand speech, generate photorealistic imagery, guarantee virality or recreate somebody else's editing video. The first Studio collection is historical/editorial. Expert Motion adds a modern second family; the remaining older basic layouts are not equivalent to Studio and still require bespoke composition.

The preview art is original illustration, not archival evidence. See [artwork provenance](reelvariants/assets/ARTWORK.md).

## Install as a Codex skill

Copy the entire `reelvariants/` directory (including SKILL.md, scripts, references **and assets**) into your project's `.agents/skills/` or Codex personal skill directory. Other compatible agents may use their Agent Skills workflow.

Attach your local source and invoke:

> $reelvariants

For an audio-only source, the skill defaults to Lucid Voice Motion and authors a visual plan from the actual narration. For creative edits of video footage, it provides a gallery of rendered templates and waits for a choice unless you name a style or request automatic selection. The agent applies [editorial retention principles](reelvariants/references/editorial-retention.md) to plan honest hooks, evidence and payoffs, then renders the final MP4s into a dedicated Desktop/ReelVariants Exports folder.

The default Studio workflow requires Python 3.10+, Pillow (lightweight local dependency), FFmpeg with libass/libx264, ffprobe and ordinary Unicode fonts (Arial/Georgia or DejaVu). `uv run --no-project --with pillow python ...` isolates the dependency if uv is installed. No API key, additional subscription, GPU, soundtrack download or external template file required. Your coding agent may have its own usage limits.

## CLI quick start

```sh
python reelvariants/scripts/documentary_templates.py
python reelvariants/scripts/documentary_templates.py --gallery my-template-gallery --category history --lang en
python reelvariants/scripts/documentary_templates.py --assets

python examples/make_demo.py
uv run --no-project --with pillow python reelvariants/scripts/documentary.py examples/documentary-plan.json --out demo/studio --dry-run
uv run --no-project --with pillow python reelvariants/scripts/documentary.py examples/documentary-plan.json --out demo/studio --art-width 540
```

Open `my-template-gallery/index.html`. The example uses synthetic silent footage, not anyone else's content. To make your own, write a plan with local source, reviewed cut times, actual spoken phrases and semantically relevant scenes. See the [Studio scene schema](reelvariants/references/documentary.md), [base plan format](reelvariants/references/plan.md), and [framing/captions](reelvariants/references/framing-captions.md). For long footage, inspect timestamped visual samples and candidate quiet gaps:

```sh
python reelvariants/scripts/review.py my-video.mp4 --out my-review --count 36 --scan-silence
```

Review actual speech instead of treating quiet gaps as automatic instructions. No duplicate captions. Output dimensions, duration, audio and decoder validity are checked; artistic judgment still requires inspecting and listening to the actual video.

### Basic and advanced legacy utilities

The v0.6 renderer remains available for simple cuts, captions, basic style overlays, auto framing and optional local synthesized accents. These are utility overlays, not Studio animations. `python reelvariants/scripts/reelvariants.py PLAN --out NEW_FOLDER` (no Pillow needed for legacy cuts). The [YouTube metadata and highlights](reelvariants/references/youtube.md), [source permissions](reelvariants/references/rights.md) and [managed import/cleanup](reelvariants/references/jobs.md) remain for explicit authorized use only; local recordings are the primary workflow. No access-restriction bypass, automatic social posting, or protected music fetching. Managed cleanup sends only its own verified temporary downloaded copy to Trash after approval, never user originals.

## Test and regenerate previews

```sh
uv run --no-project --with pillow python -m unittest discover -s tests -v
uv run --no-project --with pillow python examples/make_documentary_previews.py --out demo/regenerated-previews
uv run --no-project --with pillow python examples/make_expert_preview.py --out demo/regenerated-previews
uv run --no-project --with pillow python examples/make_kinetic_preview.py --out demo/regenerated-previews
uv run --no-project --with pillow python examples/make_template_covers.py
```

Tests exercise plan validation and scene timing, independent compositing, asset IDs, caption guards, highlight/framing logic and real FFmpeg exports. Do not commit private footage, reference clips, credentials or your exports. See [quality constraints](CONSTRAINTS.md).

Issues and focused pull requests are welcome. Please use footage you own or have permission to edit and publish.

License: MIT.
