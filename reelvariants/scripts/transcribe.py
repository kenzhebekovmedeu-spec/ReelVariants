#!/usr/bin/env python3
"""Optional local, multilingual word-timed speech transcription (faster-whisper)."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile
import wave

from reelvariants import probe, run
from audio_source import AUDIO_SUFFIXES,probe_audio
from speech_moments import normalize_words

def collect_words(segments, info, duration):
    raw=[]
    for segment in segments:
        for word in segment.words or []:
            if not word.word.strip() or word.end<=word.start:
                continue
            a,b=max(0,word.start),min(duration,word.end)
            if b<=a:continue
            conf=float(word.probability) if word.probability is not None else None
            raw.append({"text":word.word,"start":a,"end":b,"confidence":round(conf,3) if conf is not None and math.isfinite(conf) else None})
    if not raw:raise ValueError("No speech recognized. Inspect the source visually or supply reviewed timestamps.")
    clean=normalize_words(raw,duration)
    for a,b in zip(clean,raw):a["confidence"]=b["confidence"]
    return {"language":info.language,"language_probability":getattr(info,"language_probability",None),
            "engine":"faster-whisper","review_required":True,"words":clean}

def transcribe(source, model="base", language="auto", threads=2):
    meta=probe_audio(source) if Path(source).suffix.lower() in AUDIO_SUFFIXES else probe(source)
    if not meta["audio"]:raise ValueError("Source has no audio; supply actual reviewed transcript or use visual analysis.")
    if not 1<=threads<=4:raise ValueError("Use 1-4 CPU threads.")
    try:from faster_whisper import WhisperModel
    except ImportError as exc:raise ValueError("Install optional faster-whisper in an isolated Python environment, or supply reviewed word timestamps.") from exc
    with tempfile.TemporaryDirectory(prefix="rv-speech-") as tmp:
        wav=Path(tmp)/"speech.wav"
        run(["ffmpeg","-v","error","-nostdin","-n","-threads","2","-protocol_whitelist","file,crypto,data",
             "-i",str(source),"-map","0:a:0","-vn","-ac","1","-ar","16000","-c:a","pcm_s16le",str(wav)])
        engine=WhisperModel(model,device="cpu",compute_type="int8",cpu_threads=threads,num_workers=1)
        # FFmpeg already decoded a mono 16k PCM WAV; pass samples directly.
        # Avoid an extra PyAV decode and version-specific wrapper arguments.
        import numpy as np
        with wave.open(str(wav),"rb") as f:
            if (f.getnchannels(),f.getsampwidth(),f.getframerate())!=(1,2,16000):
                raise ValueError("Unexpected speech WAV format.")
            if f.getnframes()>16000*10800:
                raise ValueError("Split recordings longer than three hours before local transcription.")
            pcm=np.frombuffer(f.readframes(f.getnframes()),dtype="<i2").astype(np.float32)/32768.0
        segments,info=engine.transcribe(pcm,language=None if language=="auto" else language,
                                        word_timestamps=True,beam_size=1,vad_filter=True)
        result=collect_words(segments,info,meta["duration"])
    result["source_duration"]=meta["duration"]
    return result

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("--out",required=True,type=Path)
    p.add_argument("--model",default="base",choices=["tiny","base","small"])
    p.add_argument("--language",default="auto");p.add_argument("--threads",type=int,default=2)
    a=p.parse_args(argv)
    try:
        if a.out.exists():raise ValueError("Choose a new transcript output path.")
        result=transcribe(a.source.resolve(strict=True),a.model,a.language,a.threads)
        with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,ensure_ascii=False,indent=2)
        print(json.dumps({"language":result["language"],"words":len(result["words"]),"review_required":True,"out":str(a.out)},ensure_ascii=True))
        return 0
    except (OSError,ValueError,RuntimeError,TypeError) as exc:
        print(f"ReelVariants: {exc}",file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())