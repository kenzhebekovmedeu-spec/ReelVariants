import sys
import tempfile
import unittest
import json
import shutil
import subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"reelvariants"/"scripts"))
import documentary_templates as dt

class TestDocumentary(unittest.TestCase):
    def setUp(self):
        self.assets=dt.load_assets({},Path.cwd())
        self.scene={"kind":"artifact","start":0,"end":2,"objects":["compass"],"headline":"A hidden history","transition":"paper"}
    def test_scene_validation(self):
        s=dt.validate_scenes([self.scene],3,self.assets,30)[0]
        self.assertEqual((s["start_frame"],s["end_frame"]),(0,60))
        for bad in [dict(self.scene,objects=["made-up"]),dict(self.scene,kind="comparison"),
                    dict(self.scene,start=-1),dict(self.scene,end=9),dict(self.scene,transition="random")]:
            with self.assertRaises(ValueError):dt.validate_scenes([bad],3,self.assets,30)
        with self.assertRaises(ValueError):
            dt.validate_scenes([self.scene,dict(self.scene,start=1,end=3)],3,self.assets,30)
        with self.assertRaises(ValueError):
            dt.validate_scenes([dict(self.scene,motion={"compass":{"enter":2.5}})],3,self.assets,30)
        animated=dt.validate_scenes([dict(self.scene,motion={"compass":{"enter":.3,"entrance":"left","move":"push","emphasis":1.3}})],3,self.assets,30)[0]
        self.assertEqual(animated["motion"]["compass"]["emphasis"],1.3)
    def test_asset_paths(self):
        self.assertEqual(len(self.assets),24)
        self.assertTrue(all(x.is_file() for x in self.assets.values()))
        for bad in [{"compass":"whatever.png"},{"x":"https://example.net/img.png"}]:
            with self.assertRaises(ValueError):dt.load_assets(bad,Path.cwd())
    def test_compositing(self):
        try:
            from PIL import ImageChops
            from paper_motion import Cinema
        except ImportError:
            self.skipTest("Run the documentary tests with Pillow to exercise the new engine.")
        scene=dt.validate_scenes([self.scene],3,self.assets,30)[0]
        frames=[]
        for style in dt.TEMPLATES:
            motion=Cinema(style,scene,self.assets,360)
            a,b=motion.frame(.5,2),motion.frame(1.5,2)
            self.assertEqual(a.size,(360,640))
            self.assertIsNotNone(ImageChops.difference(a,b).getbbox())
            frames.append(a)
        self.assertIsNotNone(ImageChops.difference(frames[0],frames[1]).getbbox())
        self.assertIsNotNone(ImageChops.difference(frames[0],frames[2]).getbbox())
    def test_real_documentary_export_and_duplicate_guard(self):
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
            self.skipTest("FFmpeg not installed.")
        try:
            import PIL
        except ImportError:
            self.skipTest("Run with Pillow for Studio render.")
        import documentary as doc
        with tempfile.TemporaryDirectory() as directory:
            d=Path(directory)
            src=d/"source.mp4"
            subprocess.run(["ffmpeg","-v","error","-nostdin","-n","-f","lavfi","-i","testsrc2=s=180x320:r=24:d=2","-f","lavfi","-i","sine=frequency=440:sample_rate=24000:duration=2","-c:v","libx264","-threads","2","-c:a","aac",str(src)],check=True)
            scene=dict(self.scene,start=.25,end=1.75)
            base={"source":src.name,"width":360,"height":640,"fps":24,"framing":"crop","source_has_visible_captions":False,
                  "variants":[{"name":"first","template":"paper-archive","segments":[[0,2]],"hypothesis":"test A","scenes":[scene],"paper_sound":"paper"},
                              {"name":"second","template":"paper-editorial","segments":[[0,2]],"hypothesis":"test B","scenes":[scene]}]}
            f=d/"plan.json";f.write_text(json.dumps(base),encoding="utf8")
            _,_,plan,_=doc.read_plan(f)
            self.assertEqual(len(plan["variants"]),2)
            duplicate=dict(base["variants"][1],template="paper-archive")
            f.write_text(json.dumps(dict(base,variants=[base["variants"][0],duplicate])),encoding="utf8")
            with self.assertRaises(ValueError):doc.read_plan(f)
            f.write_text(json.dumps(dict(base,source_has_visible_captions=True)),encoding="utf8")
            with self.assertRaises(ValueError):doc.read_plan(f)
            f.write_text(json.dumps(base),encoding="utf8")
            out=d/"exports"
            self.assertEqual(doc.main([str(f),"--out",str(out),"--art-width","360"]),0)
            report=json.loads((out/"report.json").read_text(encoding="utf8"))
            self.assertTrue(all(v["actual"]["audio"] and v["actual"]["width"]==360 for v in report["variants"]))
            self.assertEqual(doc.main([str(f),"--out",str(out),"--art-width","360"]),2)
    def test_shipped_gallery(self):
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)/"gallery"
            gallery=dt.make_gallery(out,"history","ru")
            self.assertEqual(gallery.name,"index.html")
            for slug in dt.TEMPLATES:
                self.assertTrue((out/(slug+".mp4")).stat().st_size>0)
                self.assertTrue((out/(slug+".jpg")).stat().st_size>0)
            self.assertEqual(len(list((out/"art").glob("*.png"))),24)
            with self.assertRaises(ValueError):dt.make_gallery(out,"history","ru")

if __name__=="__main__":unittest.main()
