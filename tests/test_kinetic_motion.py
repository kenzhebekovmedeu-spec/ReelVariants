import sys,json,tempfile,unittest,subprocess
from pathlib import Path
from PIL import Image,ImageChops,ImageStat
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"reelvariants"/"scripts"))
import documentary_templates as dt
import documentary as studio
import kinetic_templates as kt
from kinetic_motion import Pulse
from reelvariants import probe

def src_video(path,duration,portrait=True,audio=False):
    shape="180x320" if portrait else "320x180"
    args=["ffmpeg","-v","error","-nostdin","-n","-f","lavfi","-i",f"testsrc2=s={shape}:r=24:d={duration}"]
    if audio:args+=["-f","lavfi","-i","anullsrc=r=48000:cl=mono","-shortest","-c:a","aac"]
    else:args+=["-an"]
    subprocess.run(args+["-c:v","libx264","-threads","2","-pix_fmt","yuv420p",str(path)],check=True)

class KineticTests(unittest.TestCase):
    def scenes(self):
        return [
          {"kind":"type","start":0,"end":2,"headline":"Одна главная идея","items":["Смысл","Действие","Итог"],"reveal_at":[0,.3,.75]},
          {"kind":"orbit","start":2,"end":4,"headline":"В фокусе","symbol":"target","items":["Речь","Момент"],"palette":"acid"},
          {"kind":"cascade","start":4,"end":6,"headline":"История","items":["Вопрос","Пример","Ответ"],"palette":"ice"},
          {"kind":"contrast","start":6,"end":8,"headline":"Без лишнего","items":["Длинная пауза","Ясная мысль"]},
          {"kind":"shards","start":8,"end":10,"headline":"СМЫСЛ","items":["Главная мысль"],"palette":"ember"}
        ]
    def test_native_scenes_render_real_motion_and_unicode(self):
        rows=kt.validate(self.scenes(),10,24,{},Path("."))
        self.assertEqual([x["kind"] for x in rows],list(kt.KINDS[:-1]))
        for r in rows:
            p=Pulse(r,360,{})
            first=p.frame(.28,2);last=p.frame(1.7,2)
            self.assertEqual(first.size,(360,640))
            mean=sum(ImageStat.Stat(ImageChops.difference(first,last)).mean)/3
            self.assertGreater(mean,.65,r["kind"])
    def test_invalid_semantic_scenes(self):
        raw=self.scenes()
        bad=[{**raw[0],"items":["Only"]},{**raw[0],"reveal_at":[0,1.9,2.1]},{**raw[1],"symbol":"none"},{**raw[1],"objects":["missing"]},{**raw[2],"palette":"random"},{**raw[2],"start":4,"end":4.5}]
        for row in bad:
            with self.assertRaises(ValueError):kt.validate([row],10,24,{},Path("."))
        with self.assertRaises(ValueError):kt.validate([raw[0],{**raw[1],"start":1.5}],10,24,{},Path("."))
        with self.assertRaises(ValueError):kt.validate([{"kind":"motion_insert","start":0,"end":1,"clip":"https://example.com/a.mp4"}],2,24,{},Path("."))
    def test_real_preview_and_cover(self):
        r=next(x for x in dt.catalog() if x["id"]==kt.ID)
        self.assertTrue(r["ready"])
        self.assertEqual(r["collection"],"Kinetic Motion")
        meta=probe(Path(r["preview"]))
        self.assertFalse(meta["audio"]);self.assertEqual((meta["width"],meta["height"]),(540,960))
        self.assertAlmostEqual(meta["duration"],17,delta=.1)
        with Image.open(r["cover"]) as im:im.load();self.assertEqual(im.size,(1280,800))
    def test_mixed_native_and_external_silent_insert(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/"source.mp4";clip=root/"insert.mp4";src_video(source,3,audio=True);src_video(clip,1.5)
            plan={"source":source.name,"width":360,"height":640,"fps":24,"framing":"crop","source_has_visible_captions":False,"variants":[
                {"name":"kinetic","hypothesis":"Kinetic visual","segments":[[0,3]],"template":kt.ID,"scenes":[
                    {"kind":"type","start":0,"end":1.4,"headline":"Start","items":["One","Idea"]},
                    {"kind":"motion_insert","start":1.5,"end":2.7,"clip":clip.name,"clip_start":0.1}]},
                {"name":"paper","hypothesis":"Different genre","segments":[[0,3]],"template":"paper-archive","scenes":[{"kind":"artifact","start":.25,"end":1.75,"objects":["clock"]}]}]}
            path=root/"plan.json";path.write_text(json.dumps(plan),encoding="utf8");out=root/"exports"
            self.assertEqual(studio.main([str(path),"--out",str(out),"--art-width","360"]),0)
            report=json.loads((out/"report.json").read_text(encoding="utf8"))
            self.assertEqual(len(report["variants"]),2)
            for v in report["variants"]:
                self.assertTrue(v["actual"]["audio"]);self.assertAlmostEqual(v["actual"]["duration"],3,delta=.15)
            self.assertEqual(report["variants"][0]["scenes"][1]["kind"],"motion_insert")
    def test_unfit_insert_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/"source.mp4";src_video(source,2)
            for name,portrait,audio in [("landscape.mp4",False,False),("audio.mp4",True,True),("short.mp4",True,False)]:
                clip=root/name;src_video(clip,.6 if name=="short.mp4" else 1.5,portrait,audio)
                plan={"source":source.name,"width":360,"height":640,"fps":24,"framing":"crop","source_has_visible_captions":False,"variants":[{"name":"one","hypothesis":"test","segments":[[0,2]],"template":kt.ID,"scenes":[{"kind":"motion_insert","start":0,"end":1.2,"clip":clip.name}]}]}
                p=root/"plan.json";p.write_text(json.dumps(plan),encoding="utf8")
                with self.assertRaises(ValueError):studio.read_plan(p)

if __name__=="__main__":unittest.main()
