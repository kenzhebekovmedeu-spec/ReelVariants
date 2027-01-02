import sys
import json
import unittest
import tempfile
import subprocess
from pathlib import Path
from PIL import ImageChops
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"reelvariants"/"scripts"))
from expert_templates import validate, ID
from expert_motion import ExpertFrame
import documentary as doc

class ExpertTests(unittest.TestCase):
    def scene(self,kind="workflow",**kw):
        return dict({"kind":kind,"start":.25,"end":1.75,"headline":"A clear workflow","items":["Record","Review","Export"]},**kw)
    def test_timing_semantics_and_finite_metric(self):
        sc=validate([self.scene()],2,24)[0]
        self.assertEqual((sc["start_frame"],sc["end_frame"]),(6,42))
        for bad in [self.scene(end=2.5),self.scene(items=["one"]),self.scene(kind="metric",value=float("nan"),unit="%"),self.scene(kind="interface",query=""),self.scene(kind="comparison",items=["one","two","three"]),self.scene(reveal_at=[0,.8,.2]),self.scene(kind="device",objects=["bad","bad","bad"])]:
            with self.assertRaises(ValueError):
                validate([bad],2,24)
        with self.assertRaises(ValueError):
            validate([self.scene(),self.scene(start=1.5,end=2)],2,24)
    def test_real_motion_and_distinct_scene_grammars(self):
        raw=[self.scene(),self.scene("interface",query="Find key moments"),self.scene("comparison",items=["Raw","Edited"]),
             self.scene("metric",items=[],value=3,unit="clips"),self.scene("funnel"),self.scene("device",items=["Clip library","Export","Saved"])]
        frames=[]
        for scene in raw:
            comp=ExpertFrame(validate([scene],2,24)[0],360)
            a,b=comp.frame(.20,1.5),comp.frame(1.2,1.5)
            self.assertEqual(a.size,(360,640))
            self.assertIsNotNone(ImageChops.difference(a,b).getbbox())
            frames.append(b)
        self.assertTrue(all(ImageChops.difference(a,b).getbbox() for a,b in zip(frames,frames[1:])))
    def test_optional_art_and_timed_reveals(self):
        import documentary_templates as dt
        assets=dt.load_assets({},Path.cwd())
        scene=self.scene("comparison",items=["Two looks","A result"],objects=["clock","camera"],reveal_at=[0,.6])
        sc=validate([scene],2,24,assets)[0]
        comp=ExpertFrame(sc,360,assets)
        self.assertEqual(comp.item_progress(.3,1.5,1,.1),0)
        self.assertGreater(comp.item_progress(1.3,1.5,1,.1),.9)
        self.assertEqual(comp.frame(1.3,1.5).size,(360,640))
    def test_expert_preview_in_gallery(self):
        import documentary_templates as dt
        from reelvariants import probe
        from PIL import Image
        row=next(r for r in dt.catalog() if r["id"]==ID)
        self.assertTrue(row["ready"])
        self.assertEqual(row["collection"],"Expert Motion")
        meta=probe(Path(row["preview"]))
        self.assertEqual((meta["width"],meta["height"]),(540,960))
        self.assertFalse(meta["audio"])
        with Image.open(row["poster"]) as im:self.assertEqual(im.size,(540,960))
        with tempfile.TemporaryDirectory() as temp:
            gallery=dt.make_gallery(Path(temp)/"gallery","tech","ru")
            self.assertIn(ID,gallery.read_text(encoding="utf8"))
            self.assertTrue((gallery.parent/(ID+".mp4")).exists())
    def test_real_mixed_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);src=d/"source.mp4"
            subprocess.run(["ffmpeg","-v","error","-nostdin","-n","-f","lavfi","-i","testsrc2=s=180x320:r=24:d=2","-c:v","libx264","-threads","2",str(src)],check=True)
            data={"source":src.name,"width":360,"height":640,"fps":24,"framing":"crop","source_has_visible_captions":False,"variants":[
                {"name":"expert","hypothesis":"Motion","segments":[[0,2]],"template":ID,"scenes":[self.scene()]},
                {"name":"paper","hypothesis":"Paper","segments":[[0,2]],"template":"paper-archive","scenes":[{"kind":"artifact","start":.25,"end":1.75,"objects":["clock"]}]}]}
            f=d/"plan.json";f.write_text(json.dumps(data),encoding="utf8")
            self.assertEqual(doc.main([str(f),"--out",str(d/"exports"),"--art-width","360"]),0)
            report=json.loads((d/"exports/report.json").read_text())
            self.assertEqual(len(report["variants"]),2)
            self.assertTrue(all(x["actual"]["width"]==360 for x in report["variants"]))
            self.assertEqual(doc.main([str(f),"--out",str(d/"exports"),"--art-width","360"]),2)

if __name__=="__main__":unittest.main()
