#!/usr/bin/env python3
"""Render deliberate, reproducible short-form edits from a single local video."""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path
from framing import analysis as analyse_framing, filter_for
from smart_framing import smart_shots, shot_filter
from captions import read_caption_plan, write_ass
from styles import read_style_plan, grade_filter, punch_filter, write_graphics
from sound_design import make_soundscape
from typography import prepare_ass_fonts
from color_grade import validate as validate_color_grade, filter_chain as color_filter

VIDEO_SUFFIXES = {".mp4", ".mov", ".mkv", ".webm", ".m4v"}
SAFE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}

def run(command,cwd=None):
    result = subprocess.run(command, capture_output=True, encoding="utf-8", errors="replace", cwd=cwd)
    if result.returncode:
        raise ValueError(f"{Path(command[0]).name} failed: {result.stderr[-1800:].strip()}")
    return result.stdout

def number(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{label} must be a finite number.")
    return float(value)

def probe(path):
    data = json.loads(run(["ffprobe", "-v", "error", "-protocol_whitelist", "file,crypto,data", "-show_streams", "-show_format", "-of", "json", str(path)]))
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic")), None)
    if video is None:
        raise ValueError(f"No video stream: {path.name}")
    duration = float(video.get("duration") or data["format"].get("duration") or 0)
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError(f"Unknown video duration: {path.name}")
    rotation = next((s.get("rotation",0) for s in video.get("side_data_list",[]) if "rotation" in s),0)
    dw,dh = (video["height"],video["width"]) if abs(rotation) % 180 == 90 else (video["width"],video["height"])
    return {"duration": duration, "width": video["width"], "height": video["height"], "display_width":dw,"display_height":dh,
            "fps": float(Fraction(video.get("avg_frame_rate") or "0/1")),
            "color_transfer":video.get("color_transfer"),"color_primaries":video.get("color_primaries"),"color_space":video.get("color_space"),"color_range":video.get("color_range"),
            "video_index": video["index"], "audio": any(s.get("codec_type") == "audio" for s in streams), "subtitle_tracks": [{"index":s["index"], "language":s.get("tags",{}).get("language")} for s in streams if s.get("codec_type")=="subtitle"]}

def load_plan(path, allow_same_cuts=False):
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(raw, dict):
        raise ValueError("Plan must be a JSON object.")
    source = (path.parent / raw["source"]).resolve(strict=True)
    if not source.is_file() or source.suffix.lower() not in VIDEO_SUFFIXES:
        raise ValueError("Use an existing local video file (MP4, MOV, MKV, WebM).")
    meta = probe(source)
    w, h, fps = raw.get("width", 1080), raw.get("height", 1920), raw.get("fps", 30)
    if any(type(x) is not int for x in (w, h, fps)) or not (2 <= w <= 2160 and 2 <= h <= 3840 and w % 2 == h % 2 == 0) or fps not in {24, 25, 30, 50, 60}:
        raise ValueError("Use even dimensions up to 2160x3840 and FPS 24/25/30/50/60.")
    framing = raw.get("framing", "auto")
    if framing not in {"fit", "crop", "auto", "blur", "smart"}:
        raise ValueError("framing must be auto, smart, crop, blur or fit.")
    versions = raw["variants"]
    if not isinstance(versions, list) or not 1 <= len(versions) <= 12:
        raise ValueError("Provide 1 to 12 variants.")
    names, sequences, plans = set(), set(), []
    for item in versions:
        name, hypothesis, intervals = item["name"], item["hypothesis"], item["segments"]
        if not isinstance(name, str) or not SAFE_NAME.fullmatch(name) or name.upper() in RESERVED or name.lower() in names:
            raise ValueError(f"Invalid or duplicate variant name: {name!r}")
        if not isinstance(hypothesis, str) or not hypothesis.strip():
            raise ValueError(f"Give {name} a creative hypothesis.")
        if not isinstance(intervals, list) or not 1 <= len(intervals) <= 20:
            raise ValueError(f"{name}: provide 1 to 20 intervals.")
        cuts = []
        for interval in intervals:
            if not isinstance(interval, list) or len(interval) != 2:
                raise ValueError("Every interval must be [start, end] in seconds.")
            a, b = number(interval[0], "start"), number(interval[1], "end")
            if a < 0 or b - a < 0.2 or b > meta["duration"] + 0.001:
                raise ValueError(f"{name}: invalid interval {a}–{b} for {meta['duration']:.3f}s source.")
            cuts.append((a, min(b, meta["duration"])))
        sequence = tuple(cuts)
        if sequence in sequences and not allow_same_cuts:
            raise ValueError(f"{name}: identical edit sequence; create a genuinely different edit.")
        duration = sum(b - a for a, b in cuts)
        if duration > 180:
            raise ValueError(f"{name}: variant exceeds 180 seconds.")
        focus = item.get("focus")
        if focus is not None:
            if not isinstance(focus,list) or len(focus)!=len(cuts):
                raise ValueError("Specify one focus point per segment.")
            for point in focus:
                if not isinstance(point,list) or len(point)!=2 or any(not 0<=number(x,"focus")<=1 for x in point):
                    raise ValueError("Focus points must be [x,y] in the range 0 to 1.")
        captions=read_caption_plan(item,meta,raw.get("source_has_visible_captions"))
        style_spec=read_style_plan(item,duration)
        grade=validate_color_grade(item.get("color_grade"),item.get("template") or style_spec["style"])
        if grade and color_filter(grade) and meta.get("color_transfer") in ("smpte2084","arib-std-b67"):
            raise ValueError("Tone-map HDR to an inspected SDR copy before applying an SDR color grade.")
        if style_spec["style"] and w*16!=h*9:
            raise ValueError("Creative style templates require a 9:16 canvas.")
        if any(c["anchor"]=="full" for c in style_spec["graphics"]) and (raw.get("source_has_visible_captions") is not False or meta["subtitle_tracks"]):
            raise ValueError("Confirm the actual source has no existing captions before using full-frame graphic inserts; use top/lower graphics otherwise.")
        names.add(name.lower()); sequences.add(sequence)
        plans.append({"name": name, "hypothesis": hypothesis.strip(), "segments": cuts, "duration": duration, "focus":focus, "captions":captions,"color_grade":grade, **style_spec, **{k: item[k] for k in ("editorial_score","evidence","replay","replay_evidence") if k in item}})
    return source, meta, {"width": w, "height": h, "fps": fps, "framing": framing, "source_has_visible_captions": raw.get("source_has_visible_captions"), "variants": plans, "provenance": raw.get("provenance", {})}

def render_one(source, meta, plan, variant, target):
    w, h, fps, framing = (plan[k] for k in ("width", "height", "fps", "framing"))
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-n", "-filter_complex_threads", "1"]
    filters, labels, reframe = [], [], []
    has_audio = meta["audio"]
    style=variant.get("style")
    intensity=variant.get("style_intensity",1.0)
    sound_enabled=variant.get("sound_design","none")!="none"
    for i, (start, end) in enumerate(variant["segments"]):
        duration = end - start
        punch=punch_filter(style,intensity,i,w,h) if framing!="fit" else ""
        post_punch=(","+punch) if punch else ""
        command += ["-ss", f"{start:.6f}", "-t", f"{duration:.6f}", "-threads", "2", "-protocol_whitelist", "file,crypto,data", "-i", str(source)]
        if framing == "smart":
            hint=variant["focus"][i] if variant.get("focus") else None
            if plan.get("source_has_visible_captions") is True:
                shots=[{"start":0.,"end":duration,"layout":"blur","method":"preserve-visible-captions",
                        "region":[0,0,1,1],"focus_x":.5,"focus_y":.5}]
            else:
                shots=smart_shots(source,meta,start,end,w,h,hint)
            if len(shots)>1:
                inputs=[f"s{i}_{j}" for j in range(len(shots))]
                filters.append(f"[{i}:{meta['video_index']}]split={len(shots)}"+"".join(f"[{x}]" for x in inputs))
            else: inputs=[f"{i}:{meta['video_index']}"]
            shot_labels=[]
            for j,(label,shot) in enumerate(zip(inputs,shots)):
                target_label=f"shot{i}_{j}"
                filters.extend(shot_filter(label,target_label,shot,w,h))
                shot_labels.append(f"[{target_label}]")
                reframe.append({**shot,"source_start":round(start+shot["start"],6),"source_end":round(start+shot["end"],6)})
            if len(shot_labels)>1:
                filters.append("".join(shot_labels)+f"concat=n={len(shots)}:v=1:a=0[smart{i}]")
                joined=f"[smart{i}]"
            else: joined=shot_labels[0]
            filters.append(f"{joined}fps={fps},tpad=stop_mode=clone:stop_duration=0.25,trim=duration={duration:.6f}{post_punch},setsar=1,format=yuv420p[v{i}]")
        elif framing == "blur":
            filters.append(f"[{i}:{meta['video_index']}]setpts=PTS-STARTPTS,split=2[bg{i}][fg{i}]")
            filters.append(f"[bg{i}]scale={w}:{h}:force_original_aspect_ratio=increase:force_divisible_by=2,crop={w}:{h},gblur=sigma=20[blur{i}]")
            filters.append(f"[fg{i}]scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2[front{i}]")
            filters.append(f"[blur{i}][front{i}]overlay=(W-w)/2:(H-h)/2{post_punch},setsar=1,fps={fps},format=yuv420p[v{i}]")
        elif framing == "fit":
            resize = f"scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2"
        elif framing == "auto":
            hint=variant["focus"][i] if variant.get("focus") else None
            info=analyse_framing(source,meta["video_index"],start,end,hint)
            reframe.append(info)
            resize=filter_for(w,h,info)
        else:
            resize = f"scale={w}:{h}:force_original_aspect_ratio=increase:force_divisible_by=2,crop={w}:{h}"
        if framing not in {"blur","smart"}:
            filters.append(f"[{i}:{meta['video_index']}]setpts=PTS-STARTPTS,{resize}{post_punch},setsar=1,fps={fps},format=yuv420p[v{i}]")
        labels.append(f"[v{i}]")
        if has_audio:
            filters.append(f"[{i}:a:0]asetpts=PTS-STARTPTS,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,apad,atrim=duration={duration:.6f}[a{i}]")
            labels.append(f"[a{i}]")
    caption_spec=variant.get("captions", {"mode":"preserve"})
    post=[]
    grade=color_filter(variant["color_grade"]) if variant.get("color_grade") is not None else grade_filter(style,intensity)
    if grade:post.extend([grade,"format=yuv420p"])
    font_dir=prepare_ass_fonts(target.parent) if variant.get("graphics") or caption_spec["mode"]=="add" else None
    if variant.get("graphics"):
        graphic_path=target.parent/(variant["name"]+"-graphics.ass")
        write_graphics(graphic_path,variant,w,h)
        post.append(f"ass=filename={graphic_path.name}:fontsdir={font_dir}")
    if caption_spec["mode"]=="add":
        caption_path=target.parent/(variant["name"]+"-captions.ass")
        write_ass(caption_path,caption_spec,variant["segments"],w,h)
        post.append(f"ass=filename={caption_path.name}:fontsdir={font_dir}")
    video_label="vbase" if post else "v"
    filters.append("".join(labels) + f"concat=n={len(variant['segments'])}:v=1:a={int(has_audio)}[{video_label}]" + ("[a]" if has_audio else ""))
    if post: filters.append("[vbase]"+",".join(post)+"[v]")
    audio_label="a"
    if sound_enabled:
        sound_path=target.parent/(variant["name"]+"-sound.wav")
        cut_times=[];offset=0.0
        for start,end in variant["segments"]:
            cut_times.append(offset);offset+=end-start
        make_soundscape(sound_path,variant,variant["duration"],cut_times)
        sound_index=len(variant["segments"])
        command += ["-i",str(sound_path)]
        filters.append(f"[{sound_index}:a:0]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,atrim=duration={variant['duration']:.6f}[sound]")
        if has_audio:
            filters.append("[a][sound]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[aout]")
            audio_label="aout"
        else: audio_label="sound"
    command += ["-filter_complex", ";".join(filters), "-map", "[v]"]
    if has_audio or sound_enabled:
        command += ["-map", f"[{audio_label}]", "-c:a", "aac", "-b:a", "192k"]
    command += ["-c:v", "libx264", "-preset", "fast", "-crf", "19", "-threads", "2", "-movflags", "+faststart", "-map_metadata", "0", str(target)]
    run(command,cwd=target.parent)
    actual = probe(target)
    actual["reframe"]=reframe
    actual["style"]=style
    actual["sound_design"]=variant.get("sound_design","none")
    actual["color_grade"]=variant.get("color_grade")
    actual["caption_mode"]=caption_spec["mode"]
    actual["caption_language"]=caption_spec.get("language")
    if (actual["width"], actual["height"]) != (w, h) or abs(actual["fps"] - fps) > 0.1 or abs(actual["duration"] - variant["duration"]) > max(0.15, len(variant["segments"])/fps+0.05) or actual["audio"] != (has_audio or sound_enabled):
        raise ValueError(f"Verification failed for {variant['name']}: {actual}")
    return actual

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--dry-run", action="store_true", help="Inspect input and validate plan only.")
    args = parser.parse_args(argv)
    try:
        if not all(shutil.which(x) for x in ("ffmpeg", "ffprobe")):
            raise ValueError("Install FFmpeg and ffprobe and add them to PATH.")
        source, meta, plan = load_plan(args.plan.resolve())
        print(json.dumps({"source": source.name, "source_info": meta, **plan}, ensure_ascii=True, indent=2))
        if args.dry_run:
            return 0
        output = args.out.resolve()
        if output.exists() and not output.is_dir():
            raise ValueError("Output must be a directory.")
        output.mkdir(parents=True, exist_ok=True)
        names = [v["name"] + ".mp4" for v in plan["variants"]] + ["report.json"]
        if any((output / n).exists() for n in names):
            raise ValueError("Output already contains a target; choose a new folder.")
        with tempfile.TemporaryDirectory(prefix=".reelvariants-", dir=output) as temporary:
            temp = Path(temporary)
            report = {"source": source.name, "source_info": meta, "settings": {k: plan[k] for k in ("width","height","fps","framing")}, "variants": [], "provenance": plan.get("provenance", {})}
            for variant in plan["variants"]:
                file = variant["name"] + ".mp4"
                print(f"Rendering: {file}", flush=True)
                actual = render_one(source, meta, plan, variant, temp / file)
                report["variants"].append({**variant, "file": file, "actual": actual})
            (temp / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
            for name in names:
                os.link(temp / name, output / name)  # same volume, atomic no-overwrite
        print(f"Verified {len(plan['variants'])} exports in {output}")
        return 0
    except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError) as error:
        print(f"ReelVariants: {error}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
