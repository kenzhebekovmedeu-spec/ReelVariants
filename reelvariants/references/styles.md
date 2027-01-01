# Basic overlay style library (legacy v0.6)

These are utility color/typography/ASS layouts, not the v0.7 Studio templates. For a reference-led animated collage, choose a real preview from [Studio Collection 01](documentary.md) instead. Never silently substitute these for the selected montage.

Seven original, portable profiles. Each includes a distinct color treatment, composition, motion language, cut-level framing variation and synthesized sound accents. They are editing tools, not filters that automatically make a clip viral. The agent reviews the source, decides where the styles support its content, and writes the plan. No third-party assets, fonts, music or paid AI models are bundled or required. System fonts vary by OS; inspect the actual result.

## Choose the right style

| Style ID | Best use | Visual language and edit recipe |
|---|---|---|
| `expert-motion` | A person speaking, expert tips, personal brand | Open on the strongest complete sentence. Trim repetition and pauses without cutting phonemes. Keep face on screen for most of the edit; alternate reviewed closeups, short teal callouts/pills and clean full-screen visual inserts that clarify an idea. Grade softly rather than changing the person's identity. |
| `kinetic-motion` | Tech, hook-led explainers, punchy announcements | Use a precise question or claim, compact quick cuts, large sliding/pop titles, lime accent bars, orbit/diagram motifs and meaningful words. Let graphic motion land on the actual speech beat; don't make constant typography noise. |
| `paper-documentary` | History, educational stories, essay/case study | Warm desaturated treatment, cream paper, red accent tabs, layered cards, serif headings and collage rhythm. When richer visual tools are available create original drawings/maps or permitted local archive cutouts; use depth/parallax and preserve chronology. |
| `premium-commercial` | Product, service, creator portfolio, brand | Deliberate reveals, clean hero framing, warm metallic fine lines, quiet serif cards, subtle punch-ins, elegant color. Show product/detail shots from the real source; state only verified facts/numbers. No false testimonials or invented claims. |
| `dynamic-entertainment` | Playful reels, reactions, funny fails, entertainment | Use an authentic setup, anticipation, genuine payoff/reaction, punch-ins at actual actions, comic marks and a brief pop graphic. Remove excess lead-in; do not fabricate reactions or overuse sound effects. |
| `cinematic-storytelling` | Emotional sequences, personal story, transformation | A clear visual opening, measured motivated cuts, warm restrained grade, elegant centered title, atmospheric accent and real resolution. Leave breaths when meaningful. Don't force fast edits or graphical flourishes over emotional moments. |
| `visual-explainer` | Tutorials, comparisons, technology, data | Show the real claim, process or comparison; use blue-white clean cards, directional markers, simple original diagrams and alternating footage/graphic scenes. Build charts only from verified numbers, never imply invented data. |

`python scripts/styles.py` lists all profiles. `python scripts/styles.py --recommend talking-head` prints three suggested IDs; available categories are in its `--help`. The agent can override the recommendation when the footage calls for different treatment.

## Plan fields

Use a 9:16 canvas. All `graphics` times are **relative to the final edit**, while `segments`, `focus` and speech caption cues follow the source-time rules. Each graphic has a genuine editorial reason, a headline (up to 56 characters) and optional detail (up to 100); use the actual language of the audience. No hard-coded Russian/English captions. Avoid invented claims, headline overrun and overlapping graphics.

```json
{
  "name": "expert-first",
  "hypothesis": "Lead with the real useful takeaway and demonstrate it.",
  "segments": [[2, 7], [10, 18], [24, 32]],
  "style": "expert-motion",
  "style_intensity": 0.8,
  "graphics": [
    {"start": 0.25, "end": 2.8, "kind": "title", "headline": "A real takeaway", "detail": "A concise supported explanation", "anchor": "lower"},
    {"start": 5.5, "end": 8.3, "kind": "step", "headline": "The next step", "detail": "Explain the actual action", "anchor": "full", "points": ["First real action", "Second real action"]}
  ],
  "sound_design": "sfx"
}
```

- `style` is one ID above; omit it for the previous plain renderer.
- `style_intensity` (0–1) controls the preset grade and alternating modest cut-level punch-ins. Set 0 to leave source treatment unchanged; graphic animations still work. This does not track faces or fix bad lighting magically.
- `graphics`: up to 40 nonoverlapping original-motion graphic cues, at least 0.35 seconds each. `kind` is `title`, `point`, `step`, `metric`, `compare`, `quote`, or `cta`. `anchor` is `lower` (default), `top`, or `full` (an animated full-frame graphic insert while the underlying speech continues). Full-screen inserts require confirming the input has no existing burned-in or selectable captions via plan-level `source_has_visible_captions: false`. Put an illustrative insert only where the subject's face/action is not indispensable. For a full-frame graphic, optional `points` contains 1–4 short reviewed labels (up to 32 characters each), rendered as animated sequential diagram/cards specific to the chosen style. Use actual steps or ideas, not invented data. Graphic cues are not word-for-word subtitles. Reserve space for existing or added subtitles, and check all graphic frames visually.
- `sound_design`: `none` (default, preserves source sound/no added audio), `sfx` (short original synthesized accents), or `bed` (quiet original synthesized ambient harmony plus accents). The script makes the audio locally, no external song, voice or paid model. It mixes quietly under existing sound; check speech clarity, disable if unnecessary or distracting. Not a library of commercial tracks.
- Use the established caption safeguards: a source with captions is not eligible for another subtitle layer. Review title placement independently. When the source has poor audio and no transcript, ask for clarification only if you cannot reliably analyze it with available tools; do not fabricate dialogue.

## Native renderer versus richer motion

The native renderer actually draws animated vector typography, layered cards, visual diagrams, and full-screen graphic inserts through libass, with FFmpeg grades and cut-level punch-ins. It renders offline with Python/FFmpeg. Its motion graphics are deliberately self-contained and useful; they are not continuous subject tracking, automatic 3D rendering, AI visual transformation or a full motion-design application.

For richer edits with already installed tools, use the same content analysis and style decision: create a original visual layer in HyperFrames/GSAP or Remotion, use Blender only when actual 3D materially helps, use the user's footage and simple original geometry, and set a practical preview resolution first. Inspect composition's timing, type, hierarchy, spoken context and media rights. No required separate plugin or commercial model. Do not add third-party reference footage, copyrighted soundtrack, or paid generation merely to imitate a reference. Render and review the actual result before claiming completion.
