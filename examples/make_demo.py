"""Generate a synthetic, silent video fixture. No private or third-party media."""
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parent.parent
directory = root / "demo"
directory.mkdir(exist_ok=True)
output = directory / "source.mp4"
if output.exists():
    raise SystemExit("Demo exists. Use it or choose a new path.")
subprocess.run([
    "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-n",
    "-f", "lavfi", "-i", "color=c=blue:size=320x180:rate=24:duration=2",
    "-f", "lavfi", "-i", "color=c=red:size=320x180:rate=24:duration=2",
    "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=24:duration=2",
    "-filter_complex_threads", "1", "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]",
    "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-threads", "2", str(output)
], check=True)
print(output)
