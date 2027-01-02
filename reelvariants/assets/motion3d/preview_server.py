"""Open the offline local design gallery; bind to loopback only."""
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
import webbrowser
root=Path(__file__).resolve().parent
if __name__=="__main__":
    handler=partial(SimpleHTTPRequestHandler,directory=str(root))
    with ThreadingHTTPServer(("127.0.0.1",0),handler) as httpd:
        url=f"http://127.0.0.1:{httpd.server_port}/Gallery.html"
        print("Local gallery: "+url+"  (Ctrl+C to stop)")
        webbrowser.open(url)
        try:httpd.serve_forever()
        except KeyboardInterrupt:pass
