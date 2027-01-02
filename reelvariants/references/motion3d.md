# Optional 3D Motion Library

Use this when the user explicitly wants 3D motion, camera motion, animated interfaces, transitions or visual effects. It is an additional resource library, not a replacement for the six complete Studio montage templates.

## Install once

```sh
python scripts/motion3d.py --install
python scripts/motion3d.py --verify "PATH_TO_LIBRARY"
```

The default folder is Desktop/ReelVariants 3D Library. Use an explicit alternative on other desktop configurations. No overwrite or paid dependencies. Installation copies the selected source and two actual browser-rendered frames per variant, then retrieves checksummed nonmusical runtime files from the pinned official HyperFrames registry/npm/CDN. It does not fetch videos, music or user references. No auto-download happens in the core skills.

`python scripts/motion3d.py` lists 25 entries: 20 distinct effects with 5 additional aspect adaptations, 10 portrait entries and 13 WebGL entries (including portrait alternatives). All 25 initialized and changed visibly at two timecodes on Windows with the local Chromium/Edge runtime, with no page exceptions or nonlocal network requests. Two portrait effects were also rendered and decoded to MP4. This validates the provided examples, not arbitrary custom content.

The main offline Studio gallery now includes all 25 real-frame cover JPEGs, with Studio styles and motion inserts distinguished. Open Gallery.html in the optional pack to compare the covers; run Open-3D-Gallery.cmd or python preview_server.py for live timeline playback. Refresh an existing matching library with `python scripts/motion3d.py --refresh-gallery "PATH_TO_LIBRARY"` (no new dependency download; source animations are untouched). The local-only server binds to 127.0.0.1; close it after browsing.

## Select by purpose

- Real geometry / camera: glass-shard-title-portrait, glass-hero-portrait, gallery-tunnel-portrait, code-3d-extrude-portrait, code-particle-assemble-portrait; orbit-card, cuboid-carousel, three-orbiting-cards (landscape).
- Portrait reusable motion: parallax-device-dive, multi-device-splay, locked-nucleus-orbit, particle-text-dissolve, caption-camera-follow.
- Perspective moves, layered caption treatments and transitions: camera-dolly-zoom, transitions-3d, camera-rig-depth-stack, perspective-marquee, caption-parallax-layers, caption-particle-burst, parallax-unzoom.

Landscape alternatives of the first five are also installed. Never imply CSS perspective or 2D particles are physically modeled 3D.

## Render locally

In the installed folder, after replacing demo copy with verified source content:

```sh
node render.mjs glass-shard-title-portrait --out scene.mp4 --fps 24 --scale 0.5 --start 0 --duration 4
```

Chromium/Edge, Node with WebSocket support, FFmpeg and ffprobe on PATH. Pass --browser with executable path when needed. Native resolution uses --scale 1. The local renderer seeks the actual deterministic timeline, encodes a silent MP4, checks resolution, duration and decoder validity. Run one scene at a time on weak hardware. Use 540x960 proof renders before Full HD. Do not stretch landscape footage; reframe real 3D camera/layout to 9:16, use verified portrait alternatives, or intentional designed insert. For full montage, cut around the actual words and preserve source narration. Kinetic Pulse accepts an already rendered and checked silent 9:16 `motion_insert` in its Studio plan; see [scene schema](kinetic-motion.md). Lucid Voice Motion also accepts a checked, silent portrait insert and overlays the source speech’s timed captions. Test every modified scene's opening, motion, landing, exit, safe text and actual audio alignment. Do not present fictional demo metrics as real. If actual source has existing subtitles, preserve them.

Sources: [official HyperFrames registry](https://github.com/heygen-com/hyperframes/tree/dd3cad82e8b3625393120dd23892e1a701e5acb1/registry). Upstream Apache-2.0 license and third-party notices retained. Runtime packages/assets are retrieved separately under their respective licenses; only the source, adaptations and proof frames are bundled. No private/reference footage appears.
