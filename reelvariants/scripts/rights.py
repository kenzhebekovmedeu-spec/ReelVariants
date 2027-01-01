#!/usr/bin/env python3
"""Inspect public license metadata and remember explicitly verified channel grants."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from urllib.error import URLError

from youtube_sources import youtube_id

DEFAULT_GRANTS = Path.home()/".reelvariants"/"permissions.json"
CHANNEL_ID = re.compile(r"^UC[A-Za-z0-9_-]{22}$")
CC = {"creativecommon", "creative commons attribution license (reuse allowed)", "creative commons attribution license", "creative commons attribution (cc by)", "cc by"}
STANDARD = {"youtube","standard youtube license"}

def normalize_license(value):
    if not isinstance(value,str):
        return "unknown"
    name=value.strip().casefold()
    return "cc_by" if name in CC else "standard_youtube" if name in STANDARD else "unknown"

def metadata(url):
    ident=youtube_id(url)
    canonical="https://www.youtube.com/watch?v="+ident
    key=os.environ.get("YOUTUBE_API_KEY")
    if key:
        query=urlencode({"part":"snippet,status","id":ident,"key":key,
            "fields":"items(id,snippet(title,channelId,channelTitle),status(license,privacyStatus))"})
        try:
            with urlopen(Request("https://www.googleapis.com/youtube/v3/videos?"+query),timeout=10) as response:
                raw=response.read(131073)
            if len(raw)>131072:
                raise ValueError("Metadata exceeds limit.")
            rows=json.loads(raw)["items"]
            if len(rows)==1:
                item=rows[0]
                if item.get("id") != ident:
                    raise ValueError("Metadata ID mismatch.")
                status=item.get("status",{}); snippet=item.get("snippet",{})
                return {"video_id":ident,"url":canonical,"title":snippet.get("title"),"channel_id":snippet.get("channelId"),
                    "author":snippet.get("channelTitle"),"privacy":status.get("privacyStatus","unknown"),
                    "license":normalize_license(status.get("license")),"license_source":"YouTube Data API"}
        except (OSError,URLError,ValueError,KeyError,TypeError):
            pass  # Never print the API key or request URL.
    if shutil.which("yt-dlp"):
        try:
            cmd=["yt-dlp","--ignore-config","--no-playlist","--no-cookies","--no-cookies-from-browser",
                 "--no-cache-dir","--simulate","--skip-download","--dump-single-json",
                 "--socket-timeout","10","--retries","1","--",canonical]
            r=subprocess.run(cmd,capture_output=True,encoding="utf-8",errors="replace",timeout=35)
            if r.returncode==0:
                d=json.loads(r.stdout)
                if d.get("id") != ident:
                    raise ValueError("Metadata ID mismatch.")
                return {"video_id":ident,"url":canonical,"title":d.get("title"),"author":d.get("channel") or d.get("uploader"),
                        "channel_id":d.get("channel_id"),"privacy":d.get("availability") or "unknown",
                        "license":normalize_license(d.get("license")),"license_source":"yt-dlp public metadata (no download)"}
        except (OSError,ValueError,TypeError,subprocess.TimeoutExpired):
            pass
    return {"video_id":ident,"url":canonical,"title":None,"channel_id":None,"author":None,
            "privacy":"unknown","license":"unknown","license_source":"unavailable"}

def load_grants(path):
    if not path.exists():
        return {}
    data=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data,dict):
        raise ValueError("Invalid permission registry.")
    return data

def active_grant(data, channel_id):
    if not isinstance(channel_id,str) or not CHANNEL_ID.fullmatch(channel_id):
        return None
    grant=data.get(channel_id)
    if not isinstance(grant,dict) or grant.get("channel_id")!=channel_id or grant.get("confirmed") is not True or grant.get("scope")!="channel_original_public_uploads_only":
        return None
    if grant.get("expires") and date.fromisoformat(grant["expires"]) < date.today():
        return None
    return grant

def evaluate(meta, grants):
    row=dict(meta)
    grant=active_grant(grants,row.get("channel_id"))
    public=row.get("privacy")=="public"
    edit=(row.get("license")=="cc_by" or (grant is not None and grant.get("edit") is True))
    # CC BY grants reuse rights; it is not proof that a particular extraction method is permitted.
    download=bool(public and grant and grant.get("edit") is True and grant.get("download") is True)
    row.update(edit_allowed_by_metadata_or_grant=bool(edit),
               download_preapproved_for_public_originals=download,
               saved_permission=grant,
               status="ready" if download else "needs_source_permission")
    if not public:
        row["status"]="nonpublic_or_unknown"
    row["message"]=("Recorded download and editing grant found. Confirm this is the channel's own original content and apply its conditions."
                    if download else "No applicable confirmed download grant. CC BY may establish editing rights; use a permitted source and confirm download authorization separately.")
    return row

def check(url, registry):
    return evaluate(metadata(url),load_grants(registry))

def remember(url,registry,evidence,confirmed,edit,download,commercial,expires):
    if not confirmed or not edit:
        raise ValueError("Record only an explicitly verified channel-wide editing grant.")
    u=urlsplit(evidence)
    if u.scheme!="https" or not u.hostname or u.username or u.password:
        raise ValueError("Provide a public HTTPS evidence URL.")
    if expires and date.fromisoformat(expires)<date.today():
        raise ValueError("Permission has already expired.")
    meta=metadata(url)
    channel=meta.get("channel_id")
    if not isinstance(channel,str) or not CHANNEL_ID.fullmatch(channel) or meta.get("privacy")!="public":
        raise ValueError("Cannot verify the public video and channel ID.")
    rows=load_grants(registry)
    row={"channel_id":channel,"author":meta.get("author"),"evidence":evidence,"confirmed":True,
         "edit":edit,"download":download,"commercial":commercial,"expires":expires,
         "scope":"channel_original_public_uploads_only",
         "verified_at":datetime.now(timezone.utc).isoformat()}
    rows[channel]=row
    registry.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile("w",encoding="utf-8",dir=registry.parent,delete=False) as tmp:
        json.dump(rows,tmp,indent=2,ensure_ascii=False); temp=Path(tmp.name)
    os.replace(temp,registry)
    return evaluate(meta,rows)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--registry",type=Path,default=DEFAULT_GRANTS)
    sub=p.add_subparsers(dest="command",required=True)
    c=sub.add_parser("check"); c.add_argument("url")
    r=sub.add_parser("remember"); r.add_argument("url"); r.add_argument("--evidence",required=True)
    r.add_argument("--confirmed",action="store_true"); r.add_argument("--edit",action="store_true")
    r.add_argument("--download",action="store_true"); r.add_argument("--commercial",action="store_true")
    r.add_argument("--expires",help="YYYY-MM-DD if time limited")
    a=p.parse_args(argv)
    try:
        result=check(a.url,a.registry) if a.command=="check" else remember(a.url,a.registry,a.evidence,a.confirmed,a.edit,a.download,a.commercial,a.expires)
        print(json.dumps(result,ensure_ascii=True,indent=2));return 0
    except (ValueError,OSError,TypeError,KeyError) as exc:
        print(f"ReelVariants: {exc}",file=sys.stderr);return 2
if __name__=="__main__":
    raise SystemExit(main())
