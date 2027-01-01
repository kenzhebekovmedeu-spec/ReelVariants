import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reelvariants" / "scripts"))
from youtube_sources import youtube_id, resolve
from highlights import make_plan

class YoutubeTests(unittest.TestCase):
    def test_valid_and_normalization(self):
        ident = "abcdefghijk"
        for url in [f"https://youtu.be/{ident}?si=xyz", f"https://www.youtube.com/watch?v={ident}", f"https://youtube.com/shorts/{ident}", f"https://youtube.com/live/{ident}"]:
            self.assertEqual(youtube_id(url), ident)

    def test_invalid_hosts(self):
        for url in ["https://youtube.com.evil.example/watch?v=abcdefghijk", "https://evil.example@youtube.com/watch?v=abcdefghijk", "https://youtube.com/playlist?list=123", "http://youtu.be/abcdefghijk", "https://youtube.com/watch?v=abcdefghijk&v=bcdefghijkl"]:
            with self.assertRaises(ValueError):
                youtube_id(url)

    def test_missing_source_does_not_download(self):
        with tempfile.TemporaryDirectory() as tmp:
            record = resolve("https://youtu.be/abcdefghijk", Path(tmp) / "registry.json")
            self.assertEqual(record["status"], "needs_source")
            self.assertFalse((Path(tmp) / "registry.json").exists())

class HighlightTests(unittest.TestCase):
    def make(self, start, end, hook=4):
        return {"start":start,"end":end,"template":"story","hook":hook,"context":4,"payoff":4,"evidence":"Observed example","hypothesis":"Story"}

    def test_selects_distinct_clips(self):
        data = {"candidates":[self.make(0,20,5),self.make(1,21,4),self.make(30,50,3),self.make(65,85,4)]}
        res = make_plan(data, Path("synthetic.mp4"), 100)
        self.assertEqual([v["segments"] for v in res["variants"]], [[[0.0,20.0]],[[65.0,85.0]],[[30.0,50.0]]])
        self.assertIsNone(res["variants"][0]["replay"])

    def test_requires_replay_evidence(self):
        c = self.make(0,20)
        c["replay"] = 5
        with self.assertRaises(ValueError):
            make_plan({"candidates":[c]}, Path("synthetic.mp4"), 100)

if __name__ == "__main__":
    unittest.main()
