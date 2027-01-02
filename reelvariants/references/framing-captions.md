# Short-form framing and caption rules
For short highlights, set `"framing":"smart"` and run the renderer in a Python environment with OpenCV (e.g. `uv run --no-project --with opencv-python-headless python scripts/reelvariants.py PLAN --out NEW_FOLDER`). For Studio, include Pillow as well. The bundled YuNet model detects faces on five small samples per shot; a static median crop avoids jitter. Distinct wide faces or low-motion faceless slides keep the full image over a full-height blurred background. Moving faceless action can use the existing motion crop. Reviewed explicit focus overrides detections. If OpenCV is absent or sampling fails it falls back honestly to the existing motion/center heuristic; inspect the report's framing methods. When visible captions are confirmed, smart mode retains the whole frame over the blurred background. The detector does not identify an active speaker or know which person matters; review actual frames, especially when several people appear. Do not claim face tracking when the report says fallback.

Default auto framing fills the entire 9:16 canvas. It samples each selected interval at low resolution, detects stable symmetric black borders, and centers the crop on a bounded motion heuristic. It is not face tracking. Review shots; if the subject is off-center or motion is misleading, give explicit normalized subject points, one per cut:

```json
{"name":"comedy","hypothesis":"Reaction with a clear payoff","segments":[[10,20],[35,55]],"focus":[[0.75,0.5],[0.4,0.5]]}
```

Explicit crop is fixed-center fill. Fit intentionally preserves the whole horizontal image with padding and should not be used for normal Shorts unless requested. For game+facecam, wide subtitles or two important subjects which cannot fit safely in a crop, choose the built-in blur framing (full-height blurred source behind the complete foreground), or design a split layout with the available editor; never cut away a vital reaction or readable baked-in subtitle just to fill the frame.

Before adding captions, inspect actual frames for visible burned-in text and use FFprobe subtitle track metadata. If existing visible captions or subtitle tracks exist, do not layer another set. The default preserve mode leaves existing pixels unchanged except reframing; it does not automatically copy selectable subtitle streams. Ask if the user needs a specific selectable track preserved. For the source without existing captions, the agent may insert short, reviewed cues in the original speech language or requested audience language. Do not assume Russian, invent speech or generate translation from guessed words. Translate the actual transcript when requested. The renderer burns provided cues with safe margins when the input was checked as caption-free.

```json
{
  "source":"my-video.mp4",
  "source_has_visible_captions":false,
  "framing":"auto",
  "variants":[
    {"name":"clip-es","hypothesis":"Spanish audience","segments":[[10,20]],
     "captions":{"mode":"add","language":"es","cues":[[11,13,"Texto revisado"],[14,16,"Otra frase"]]}}
  ]
}
```
The cues use original source timestamps; the renderer maps them across cuts. Existing, unknown or unreviewed captions: use preserve or omit the field. Output language is an editing decision, not an automatic translation model. Avoid irrelevant meme/sticker inserts. Use meaningful cuts, reaction/reveal and short pauses; let audio finish. Preserve moment context, don't make false reactions or exaggerate popularity.
