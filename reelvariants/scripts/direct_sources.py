"""Import an explicitly authorized direct HTTPS media file without browser cookies."""
import ipaddress
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, unquote
from urllib.request import Request, HTTPRedirectHandler, build_opener
from urllib.error import URLError
import socket
import time

from reelvariants import VIDEO_SUFFIXES

MAX_BYTES=2*1024**3

def validate_https(url, require_suffix=True):
    u=urlsplit(url)
    if u.scheme!="https" or not u.hostname or u.username or u.password or u.port not in (None,443):
        raise ValueError("Use a direct HTTPS video link without embedded credentials.")
    host=u.hostname.rstrip(".").lower()
    if host=="localhost" or host.endswith((".local",".localhost")):
        raise ValueError("Use a publicly reachable or authorized local video file.")
    try:address=ipaddress.ip_address(host)
    except ValueError:address=None
    if address is not None and not address.is_global:
        raise ValueError("Private or local network addresses are not direct sources.")
    suffix=Path(unquote(u.path)).suffix.lower()
    if require_suffix and suffix not in VIDEO_SUFFIXES:
        raise ValueError("A direct link must identify an MP4, MOV, MKV, WebM or M4V file; use the YouTube workflow for watch pages.")
    return u,suffix

def direct_url(url):
    u,suffix=validate_https(url)
    # Do not persist a signed URL query or fragment in job records/reports.
    return suffix,urlunsplit((u.scheme,u.netloc,u.path,"",""))

def public_host(url):
    u,_=validate_https(url,False)
    try:addresses=socket.getaddrinfo(u.hostname,443,0,socket.SOCK_STREAM)
    except OSError as exc:raise ValueError("Direct media host cannot be resolved.") from exc
    if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global for a in addresses):
        raise ValueError("Direct media host resolves to a non-public address.")

class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        public_host(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def download_direct(url,folder):
    suffix,_=direct_url(url)
    public_host(url)
    target=folder/("source"+suffix);part=folder/"download.part"
    request=Request(url,headers={"User-Agent":"ReelVariants/0.8","Accept":"video/*, application/octet-stream"})
    opener=build_opener(SafeRedirect())
    try:
        with opener.open(request,timeout=20) as response:
            content_type=response.headers.get_content_type()
            if not(content_type.startswith("video/") or content_type=="application/octet-stream"):
                raise ValueError("Link did not return a direct video file (HTML pages are not media).")
            size=response.headers.get("Content-Length")
            if size is not None and not 0<int(size)<=MAX_BYTES:
                raise ValueError("Direct source is empty or exceeds the 2 GiB limit.")
            total=0;started=time.monotonic()
            with part.open("xb") as f:
                while True:
                    chunk=response.read(1024*1024)
                    if not chunk:break
                    total+=len(chunk)
                    if total>MAX_BYTES or time.monotonic()-started>600:
                        raise ValueError("Direct source exceeds the size or download time limit.")
                    f.write(chunk)
            if not total or (size is not None and total!=int(size)):
                raise ValueError("Direct source download was incomplete.")
            part.rename(target)
            return target
    except (URLError,OSError) as exc:
        raise ValueError("Direct video download failed; use a valid accessible media link or local file.") from exc