#!/usr/bin/env python3
"""Manage disposable video working copies and keep approved exports separate."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import uuid
from datetime import datetime
from pathlib import Path

from reelvariants import VIDEO_SUFFIXES, probe, run
from youtube_sources import youtube_id, resolve, DEFAULT_REGISTRY
from direct_sources import direct_url, download_direct
from rights import check, DEFAULT_GRANTS

DEFAULT_JOBS = Path.home() / ".reelvariants" / "jobs"
DEFAULT_EXPORTS = Path.home() / "Desktop" / "ReelVariants Exports"
JOB_ID = re.compile(r"^[a-f0-9]{32}$")
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}\.mp4$", re.ASCII)

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else old_sha(f)
def old_sha(f):
    h = hashlib.sha256()
    for chunk in iter(lambda: f.read(1024*1024), b""):
        h.update(chunk)
    return h.hexdigest()

def make_job(jobs_root, out_root):
    root = jobs_root.expanduser().resolve()
    exports = out_root.expanduser().resolve()
    if root == exports or root in exports.parents or exports in root.parents:
        raise ValueError("The temporary and permanent output roots must be separate.")
    ident = uuid.uuid4().hex
    folder = root / ident
    folder.mkdir(parents=True, exist_ok=False)
    output = exports / ("ReelVariants-" + datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + ident[:8])
    return ident, folder, output

def write_job(ident, folder, output, file, origin, provenance):
    if not file.is_file() or file.is_symlink() or file.resolve().parent != folder.resolve() or file.stem != "source" or file.suffix.lower() not in VIDEO_SUFFIXES:
        raise ValueError("Working copy is not a managed source file.")
    data = {"id":ident,"origin":origin,"source":file.name,"sha256":sha(file),"output":str(output),
            "provenance":provenance,"state":"source_ready"}
    with (folder/"job.json").open("x",encoding="utf-8") as f:
        json.dump(data,f,indent=2)
    return {**data,"source_path":str(file),"output":str(output)}

def stage(file, jobs_root, out_root, provenance=None):
    file = file.expanduser().resolve(strict=True)
    if not file.is_file() or file.suffix.lower() not in VIDEO_SUFFIXES:
        raise ValueError("Choose an authorized local video file.")
    probe(file)
    ident, folder, output = make_job(jobs_root,out_root)
    target = folder / ("source"+file.suffix.lower())
    shutil.copyfile(file,target)
    return write_job(ident,folder,output,target,"local_working_copy",provenance or {})

def fetch_command(url, folder, audio_mode):
    ident = youtube_id(url)
    canonical = "https://www.youtube.com/watch?v="+ident
    if audio_mode == "visual-only":
        fmt = "bv[acodec=none][ext=mp4][height<=1080]/bv[acodec=none][height<=1080]"
    elif audio_mode == "original-speech":
        fmt = "bv[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080][ext=mp4]"
    else:
        raise ValueError("Unknown audio mode.")
    return ["yt-dlp","--ignore-config","--no-playlist","--no-cookies","--no-cookies-from-browser","--no-cache-dir",
            "--no-overwrites","--no-progress","--restrict-filenames","--max-filesize","2G","--socket-timeout","15","--retries","2","--fragment-retries","2",
            "--format",fmt,"--merge-output-format","mp4","--output",str(folder/"source.%(ext)s"),"--",canonical]

def fetch(url, jobs_root, out_root, audio_mode, authorized, speech_confirmed, provenance=None):
    if not authorized:
        raise ValueError("Confirm that downloading and editing this exact video is permitted before fetching.")
    if audio_mode == "original-speech" and not speech_confirmed:
        raise ValueError("Original-speech mode requires confirmation that the accessible soundtrack contains no protected music.")
    if not shutil.which("yt-dlp") or not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise ValueError("Install yt-dlp, FFmpeg and ffprobe from their official sources.")
    ident, folder, output = make_job(jobs_root,out_root)
    try:
        run(fetch_command(url,folder,audio_mode))
        files = [p for p in folder.iterdir() if p.is_file() and p.stem == "source" and p.suffix.lower() in VIDEO_SUFFIXES]
        if len(files) != 1:
            raise ValueError("Expected exactly one complete source video.")
        file = files[0]
        meta = probe(file)
        if audio_mode == "visual-only" and meta["audio"]:
            raise ValueError("Visual-only import unexpectedly contains audio; do not use it.")
        canonical = "https://www.youtube.com/watch?v="+youtube_id(url)
        return write_job(ident,folder,output,file,"authorized_youtube_download",{**(provenance or {}),"source_url":canonical,"audio_mode":audio_mode})
    except Exception:
        print(f"Import incomplete; files retained for inspection in {folder}. No automatic deletion.",file=sys.stderr)
        raise

def prepare(source,jobs_root,out_root,audio_mode="visual-only",authorized=False,speech_confirmed=False,
            silent_confirmed=False,registry=DEFAULT_REGISTRY,grants=DEFAULT_GRANTS):
    """One source entry point: registered local copy, authorized URL, or local file."""
    if not isinstance(source,str) or not source.strip():raise ValueError("Supply a video file or URL.")
    if not source.startswith(("http://","https://")):
        return stage(Path(source),jobs_root,out_root)
    if audio_mode not in {"visual-only","original-speech"}:raise ValueError("Unknown audio mode.")
    try:ident=youtube_id(source)
    except ValueError:ident=None
    if ident:
        found=resolve(source,registry)
        if found["status"]=="ready":
            return stage(Path(found["source"]),jobs_root,out_root,{"source_url":found["url"],"import":"registered-local"})
        provenance={}
        if not authorized:
            decision=check(source,grants)
            if not decision["download_preapproved_for_public_originals"]:
                return {"status":"needs_source_permission","source_url":found["url"],
                        "message":decision["message"],"author":decision.get("author"),"title":decision.get("title")}
            authorized=True
            provenance={k:decision[k] for k in ("author","title","channel_id","license") if decision.get(k)}
        return fetch(source,jobs_root,out_root,audio_mode,authorized,speech_confirmed,provenance)
    _,public_link=direct_url(source)
    if not authorized:raise ValueError("Confirm permission to download and edit this direct video.")
    if audio_mode=="visual-only" and not silent_confirmed:
        raise ValueError("Direct file visual-only mode requires confirmation that the file itself has no audio track.")
    if audio_mode=="original-speech" and not speech_confirmed:
        raise ValueError("Confirm the source is original/authorized speech without protected music.")
    ident,folder,output=make_job(jobs_root,out_root)
    try:
        file=download_direct(source,folder)
        meta=probe(file)
        if audio_mode=="visual-only" and meta["audio"]:
            raise ValueError("Direct file has an audio stream despite visual-only confirmation; do not use it.")
        return write_job(ident,folder,output,file,"authorized_direct_download",{"source_url":public_link,"audio_mode":audio_mode})
    except Exception:
        print(f"Import incomplete; working files retained in {folder}. No automatic deletion.",file=sys.stderr)
        raise

def read_job(ident, jobs_root):
    if not JOB_ID.fullmatch(ident):
        raise ValueError("Invalid managed job ID.")
    root = jobs_root.expanduser().resolve(strict=True)
    folder = root / ident
    if folder.is_symlink() or folder.resolve(strict=True).parent != root:
        raise ValueError("Job folder is not within the managed root.")
    p = folder/"job.json"
    if p.is_symlink() or p.resolve(strict=True).parent != folder:
        raise ValueError("Invalid job record.")
    data = json.loads(p.read_text(encoding="utf-8"))
    if data.get("id") != ident or data.get("origin") not in {"local_working_copy","authorized_youtube_download","authorized_direct_download"}:
        raise ValueError("Job record does not identify a managed working copy.")
    path = folder / data["source"]
    if path.name != data["source"] or path.stem != "source" or path.suffix.lower() not in VIDEO_SUFFIXES or path.is_symlink() or path.resolve().parent != folder:
        raise ValueError("Invalid disposable source path.")
    return folder,p,path,data

def recycle_file(path):
    # Never permanently delete as a fallback.
    if os.name == "nt":
        env = os.environ.copy()
        env["REELVARIANTS_TRASH_PATH"] = str(path)
        command = ("$ErrorActionPreference='Stop'; Add-Type -AssemblyName Microsoft.VisualBasic; "
                   "[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile("
                   "$env:REELVARIANTS_TRASH_PATH,"
                   "[Microsoft.VisualBasic.FileIO.UIOption]::OnlyErrorDialogs,"
                   "[Microsoft.VisualBasic.FileIO.RecycleOption]::SendToRecycleBin)")
        subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",command],env=env,check=True,capture_output=True)
    else:
        try:
            from send2trash import send2trash
        except ImportError as exc:
            raise ValueError("Install optional send2trash to use the system Trash. Working copy retained.") from exc
        send2trash(str(path))
    if path.exists():
        raise ValueError("Recycle Bin operation did not remove the working copy from the job folder.")

def finish(ident,jobs_root,approved,expected=3):
    if not approved:
        raise ValueError("Explicit user approval of completed MP4s is required.")
    if not 1 <= expected <= 12:
        raise ValueError("Invalid expected clip count.")
    folder,record,source,data = read_job(ident,jobs_root)
    if data["state"] != "source_ready" or not source.is_file():
        raise ValueError("No pending managed working copy; nothing to recycle.")
    if sha(source) != data["sha256"]:
        raise ValueError("Working copy changed; retain it for inspection.")
    out = Path(data["output"]).resolve(strict=True)
    if not out.is_dir() or out == folder or folder in out.parents or out in folder.parents:
        raise ValueError("Permanent exports must be separate from the temporary job.")
    report = json.loads((out/"report.json").read_text(encoding="utf-8"))
    clips=report["variants"]
    if report.get("source") != source.name or len(clips) != expected:
        raise ValueError("Output report does not match this job or all expected clips are not ready.")
    names=set()
    for clip in clips:
        name=clip["file"]
        if not isinstance(name,str) or not NAME.fullmatch(name) or name.lower() in names:
            raise ValueError("Invalid or duplicate export filename.")
        file=out/name
        if file.is_symlink() or not file.is_file() or file.resolve().parent != out:
            raise ValueError("A final MP4 is missing.")
        meta=probe(file)
        expected_meta=clip["actual"]
        if abs(meta["duration"]-expected_meta["duration"])>0.12 or meta["width"]!=expected_meta["width"] or meta["height"]!=expected_meta["height"]:
            raise ValueError("Final export differs from the verified report.")
        names.add(name.lower())
    recycle_file(source)
    data["state"]="source_recycled"
    data["approved_exports"]=sorted(names)
    record.write_text(json.dumps(data,indent=2),encoding="utf-8")
    return {"id":ident,"state":data["state"],"retained":str(out),"clips":sorted(names),"message":"Only the managed working copy was sent to the system Recycle Bin/Trash. Empty it yourself if desired."}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs-root",type=Path,default=DEFAULT_JOBS)
    p.add_argument("--out-root",type=Path,default=DEFAULT_EXPORTS)
    sp=p.add_subparsers(dest="command",required=True)
    f=sp.add_parser("fetch"); f.add_argument("url"); f.add_argument("--authorized",action="store_true")
    f.add_argument("--audio",choices=["visual-only","original-speech"],default="visual-only")
    f.add_argument("--speech-confirmed",action="store_true")
    f.add_argument("--use-saved-permissions",action="store_true")
    f.add_argument("--permissions-registry",type=Path,default=DEFAULT_GRANTS)
    q=sp.add_parser("prepare");q.add_argument("source")
    q.add_argument("--authorized",action="store_true")
    q.add_argument("--audio",choices=["visual-only","original-speech"],default="visual-only")
    q.add_argument("--speech-confirmed",action="store_true");q.add_argument("--silent-confirmed",action="store_true")
    q.add_argument("--registry",type=Path,default=DEFAULT_REGISTRY)
    q.add_argument("--permissions-registry",type=Path,default=DEFAULT_GRANTS)
    s=sp.add_parser("stage"); s.add_argument("file",type=Path)
    c=sp.add_parser("finish"); c.add_argument("id"); c.add_argument("--approved",action="store_true"); c.add_argument("--expected",type=int,default=3)
    args=p.parse_args(argv)
    try:
        if args.command=="fetch":
            authorized=args.authorized
            if args.use_saved_permissions:
                decision=check(args.url,args.permissions_registry)
                if not decision["download_preapproved_for_public_originals"]:
                    raise ValueError(decision["message"])
                authorized=True
            result=fetch(args.url,args.jobs_root,args.out_root,args.audio,authorized,args.speech_confirmed)
        elif args.command=="prepare":
            result=prepare(args.source,args.jobs_root,args.out_root,args.audio,args.authorized,args.speech_confirmed,args.silent_confirmed,args.registry,args.permissions_registry)
        elif args.command=="stage":
            result=stage(args.file,args.jobs_root,args.out_root)
        else:
            result=finish(args.id,args.jobs_root,args.approved,args.expected)
        print(json.dumps(result,indent=2,ensure_ascii=True)); return 3 if result.get("status")=="needs_source_permission" else 0
    except (OSError,ValueError,KeyError,TypeError,subprocess.CalledProcessError) as exc:
        print(f"ReelVariants: {exc}",file=sys.stderr); return 2

if __name__=="__main__":
    raise SystemExit(main())
