import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "reelvariants" / "scripts" / "reelvariants.py"

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
class RenderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.source = self.root / "source.mp4"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=160x90:rate=24:duration=3", "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000", "-t", "3", "-c:v", "libx264", "-c:a", "aac", "-threads", "2", str(self.source)], check=True)
        self.plan = {"source": "source.mp4", "width": 180, "height": 320, "fps": 24, "variants": [
            {"name": "a", "hypothesis": "Early moment first.", "segments": [[0, 0.75], [1.5, 2.25]]},
            {"name": "b", "hypothesis": "Later moment first.", "segments": [[1.5, 2.25], [0, 0.75]]}]}

    def tearDown(self):
        self.tmp.cleanup()

    def invoke(self, *flags):
        path = self.root / "plan.json"
        path.write_text(json.dumps(self.plan), encoding="utf-8")
        return subprocess.run([sys.executable, str(CLI), str(path), "--out", str(self.root / "outputs"), *flags], capture_output=True, text=True)

    def test_render_and_no_overwrite(self):
        original = self.source.read_bytes()
        self.assertEqual(self.invoke("--dry-run").returncode, 0)
        self.assertFalse((self.root / "outputs").exists())
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads((self.root / "outputs/report.json").read_text())
        self.assertEqual(len(report["variants"]), 2)
        for item in report["variants"]:
            self.assertTrue(item["actual"]["audio"])
            self.assertEqual(item["actual"]["width"], 180)
            self.assertAlmostEqual(item["actual"]["duration"], 1.5, delta=0.12)
        self.assertNotEqual((self.root/"outputs/a.mp4").read_bytes(), (self.root/"outputs/b.mp4").read_bytes())
        self.assertEqual(self.source.read_bytes(), original)
        self.assertNotEqual(self.invoke().returncode, 0)

    def test_invalid_range(self):
        self.plan["variants"][0]["segments"] = [[0, 10]]
        self.assertNotEqual(self.invoke("--dry-run").returncode, 0)

    def test_duplicate_sequence(self):
        self.plan["variants"][1]["segments"] = self.plan["variants"][0]["segments"]
        self.assertNotEqual(self.invoke("--dry-run").returncode, 0)

if __name__ == "__main__":
    unittest.main()
