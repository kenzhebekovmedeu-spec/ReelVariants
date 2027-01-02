"""Read-only probing of an owned local voiceover (no network protocols)."""
from pathlib import Path
import json,math,subprocess

AUDIO_SUFFIXES={".wav",".mp3",".m4a",".aac",".flac",".ogg",".opus",".wma"}
def probe_audio(source):
    p=Path(source).resolve(strict=True)
    if not p.is_file() or p.suffix.lower() not in AUDIO_SUFFIXES:
        raise ValueError("Provide a local narration WAV, MP3, M4A, AAC, FLAC or OGG/Opus.")
    cmd=["ffprobe","-v","error","-protocol_whitelist","file,crypto,data","-show_streams","-show_format","-of","json",str(p)]
    info=json.loads(subprocess.check_output(cmd))
    stream=next((x for x in info.get("streams",[]) if x.get("codec_type")=="audio"),None)
    if stream is None:raise ValueError("No audio stream found.")
    try:duration=float(stream.get("duration") or info["format"]["duration"])
    except (ValueError,KeyError):duration=float(info["format"]["duration"])
    if not math.isfinite(duration) or duration<=0:raise ValueError("Unknown audio duration.")
    return {"duration":duration,"audio":True,"codec":stream.get("codec_name"),"channels":stream.get("channels"),"sample_rate":stream.get("sample_rate")}

def waveform(source,duration):
    """Actual decoded speech amplitude for the illustrative editor timeline."""
    from array import array
    raw=subprocess.check_output(["ffmpeg","-v","error","-nostdin","-protocol_whitelist","file,crypto,data","-i",str(source),"-map","0:a:0","-vn","-ac","1","-ar","4000","-t",str(duration),"-f","s16le","-"])
    a=array("h");a.frombytes(raw)
    chunks=[]
    for i in range(0,len(a),400):
        x=a[i:i+400];chunks.append(math.sqrt(sum(v*v for v in x)/max(1,len(x))))
    peak=max(chunks or [1]) or 1
    return [min(1,v/peak) for v in chunks]
