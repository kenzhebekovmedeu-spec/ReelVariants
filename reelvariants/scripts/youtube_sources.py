#!/usr/bin/env python3
"""Resolve a YouTube link to an explicitly registered, authorized local source."""
import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urlsplit, urlencode
from urllib.request import Request, urlopen
from urllib.error import URLError

from reelvariants import VIDEO_SUFFIXES, probe

DEFAULT_REGISTRY = Path.home() / ".reelvariants" / "sources.json"
VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")

def youtube_id(link):
    u = urlsplit(link)
    if u.scheme != "https" or u.username or u.password or u.port is not None:
        raise ValueError("Use an HTTPS YouTube video URL.")
    host, path = u.hostname, u.path.rstrip("/")
    parts = path.split("/")
    if host == "youtu.be" and len(parts) == 2:
        ident = parts[1]
    elif host in {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}:
        values = parse_qs(u.query).get("v", []) if path == "/watch" else []
        if len(values) == 1:
            ident = values[0]
        elif len(parts) == 3 and parts[1] in {"shorts", "live", "embed"}:
            ident = parts[2]
        else:
            raise ValueError("Use a single video URL, not a playlist or channel.")
    else:
        raise ValueError("Unsupported YouTube URL.")
    if not VIDEO_ID.fullmatch(ident):
        raise ValueError("Invalid YouTube video ID.")
    return ident

def load_registry(path):
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or any(not VIDEO_ID.fullmatch(k) or not isinstance(v, str) for k, v in data.items()):
        raise ValueError("Invalid local source registry.")
    return data

def check_file(path):
    path = Path(path).expanduser().resolve(strict=True)
    if not path.is_file() or path.suffix.lower() not in VIDEO_SUFFIXES:
        raise ValueError("Choose an existing local video file.")
    probe(path)
    return path

def resolve(link, registry):
    ident = youtube_id(link)
    record = {"video_id": ident, "url": "https://www.youtube.com/watch?v=" + ident,
              "studio_url": "https://studio.youtube.com/video/" + ident + "/edit"}
    file = load_registry(registry).get(ident)
    if file:
        try:
            record.update(status="ready", source=str(check_file(file)))
            return record
        except (OSError, ValueError, KeyError):
            pass
    record.update(status="needs_source", message="Use the creator's authorized source file, or download your own upload in YouTube Studio and register it once.",
                  help_url="https://support.google.com/youtube/answer/56100")
    return record

def register(link, file, registry):
    ident = youtube_id(link)
    local = check_file(file)
    rows = load_registry(registry)
    if ident in rows and rows[ident] != str(local) and Path(rows[ident]).exists():
        raise ValueError("This video already has a different registered source. Use a separate registry or retain the existing source.")
    rows[ident] = str(local)
    registry.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=registry.parent, delete=False) as tmp:
        json.dump(rows, tmp, indent=2)
        temp_path = Path(tmp.name)
    os.replace(temp_path, registry)
    return resolve(link, registry)

def inspect(link):
    """Read public title and creator metadata only, never audiovisual content."""
    ident = youtube_id(link)
    canonical = "https://www.youtube.com/watch?v=" + ident
    req = Request("https://www.youtube.com/oembed?" + urlencode({"url": canonical, "format": "json"}),
                  headers={"User-Agent": "ReelVariants/0.2"})
    try:
        with urlopen(req, timeout=10) as result:
            raw = result.read(65537)
        if len(raw) > 65536:
            raise ValueError("Metadata response too large.")
        payload = json.loads(raw)
        return {"status": "metadata_ready", "video_id": ident, "url": canonical,
                "title": payload.get("title"), "author": payload.get("author_name"),
                "author_url": payload.get("author_url")}
    except (URLError, OSError, ValueError, TypeError):
        return {"status": "metadata_unavailable", "video_id": ident, "url": canonical,
                "message": "Public metadata unavailable; inspect the watch page manually. No media was downloaded."}

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["inspect", "resolve", "register"])
    p.add_argument("url")
    p.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    p.add_argument("--file", type=Path, help="An authorized original or official Studio export.")
    args = p.parse_args(argv)
    try:
        if args.command == "inspect":
            result = inspect(args.url)
        elif args.command == "register":
            if args.file is None:
                raise ValueError("register requires --file.")
            result = register(args.url, args.file, args.registry)
        else:
            result = resolve(args.url, args.registry)
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0 if result["status"] in {"ready", "metadata_ready"} else 3
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"ReelVariants: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
