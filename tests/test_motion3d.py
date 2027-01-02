import sys,json,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"reelvariants"/"scripts"))
import motion3d as m

class Motion3DTests(unittest.TestCase):
    def test_catalog_real_proofs_and_distinct_ids(self):
        rows=m.rows()
        self.assertEqual(len(rows),25)
        self.assertEqual(len({r["id"] for r in rows}),25)
        self.assertEqual(sum(r["width"]==1080 and r["height"]==1920 for r in rows),10)
        self.assertEqual(sum(r["kind"].startswith("WebGL") for r in rows),13)
        for row in rows:
            self.assertEqual(row["status"],"browser-verified")
            self.assertGreater(row["mean_frame_difference"],.5)
            self.assertTrue((m.BUNDLE/row["source"]).is_file())
            self.assertEqual(len(row["preview"]),2)
            for p in row["preview"]:
                self.assertTrue((m.BUNDLE/p["file"]).is_file())
    def test_pinned_manifest_safe(self):
        rows=m.manifest()
        self.assertEqual(len(rows),len({x["path"] for x in rows}))
        for x in rows:
            m.safe_path(m.BUNDLE,x["path"])
            self.assertEqual(len(x["sha256"]),64)
            if "url" in x:self.assertTrue(m.allowed(x["url"]))
            self.assertNotIn(Path(x["path"]).suffix.lower(),(".mp3",".wav",".mp4",".mov"))
        for bad in ["https://evil.example/anything","https://cdn.jsdelivr.net/npm/three@latest/build/three.js","http://static.heygen.ai/hyperframes-oss/registry-assets/foo.png","https://cdn.jsdelivr.net/npm/three@0.184.0/build/three.core.js?url=evil"]:
            self.assertFalse(m.allowed(bad))
        for bad in ["../x","C:/secret","/tmp/else","a\\..\\b"]:
            with self.assertRaises(ValueError):m.safe_path(m.BUNDLE,bad)
    def test_derive_only_expected_camera_fields(self):
        src=b"1920/1080;1920/1080;1920/1080;i.setSize(1920,1080,\n"
        cooked=m.derive(src,"shard-portrait")
        self.assertEqual(cooked,b"1080/1920;1080/1920;1080/1920;i.setSize(1080,1920,\r\n")
        with self.assertRaises(ValueError):m.derive(b"unexpected","shard-portrait")
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):m.install(Path(d))

if __name__=="__main__":unittest.main()
