import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "reelvariants" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from styles import STYLES, recommend, read_style_plan, write_graphics, grade_filter
from sound_design import make_soundscape
from review import silence_candidates

class StyleTests(unittest.TestCase):
    def test_catalog_and_recommendations(self):
        self.assertEqual(set(STYLES), {"kinetic-motion", "paper-documentary", "premium-commercial", "dynamic-entertainment", "cinematic-storytelling", "visual-explainer", "expert-motion"})
        self.assertEqual(recommend("talking-head")[0], "expert-motion")
        self.assertEqual(len(set(recommend("product"))), 3)
        self.assertEqual(recommend("history")[0], "paper-documentary")
        self.assertEqual(len(set(grade_filter(s, 1) for s in STYLES)), 7)

    def test_validation(self):
        for bad in [{"style":"missing"}, {"style":"expert-motion","graphics":[{"start":0,"end":9,"headline":"wrong range"}]}, {"style":"expert-motion","graphics":[{"start":0,"end":1,"headline":"a","anchor":"outside"}]}, {"style":"expert-motion","sound_design":"unknown"}, {"style":"expert-motion","graphics":[{"start":0,"end":1,"headline":"a","points":["invalid lower card"]}]}, {"graphics":[{"start":0,"end":1,"headline":"no style"}]}]:
            with self.assertRaises(ValueError): read_style_plan(bad, 2)
        spec=read_style_plan({"style":"expert-motion","graphics":[{"start":0,"end":1,"headline":"A useful point","detail":"Confirmed example"}]}, 2)
        self.assertEqual(spec["style"], "expert-motion")
        self.assertEqual(spec["graphics"][0]["anchor"], "lower")
        self.assertEqual(spec["sound_design"], "none")

    def test_graphics_and_sound_are_distinct(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            result = []
            for style in STYLES:
                spec=read_style_plan({"style":style,"graphics":[{"start":0,"end":1.5,"headline":"One original idea","detail":"{no ASS injection}"}],"sound_design":"sfx"}, 2)
                overlay=path/f"{style}.ass"
                write_graphics(overlay,spec,540,960)
                result.append(overlay.read_text(encoding="utf-8-sig"))
                wav=path/f"{style}.wav"
                make_soundscape(wav,spec,2,[0,1])
                self.assertGreater(wav.stat().st_size,1000)
                self.assertIn("Dialogue:",result[-1])
                self.assertNotIn("{no ASS injection}",result[-1])
            self.assertEqual(len(set(result)),7)

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
class StyleRenderTests(unittest.TestCase):
    def test_seven_templates_and_silent_default(self):
        with tempfile.TemporaryDirectory() as directory:
            temp=Path(directory); source=temp/"source.mp4"
            subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-f","lavfi","-i","testsrc2=size=160x90:rate=24:duration=4","-c:v","libx264","-threads","2",str(source)],check=True)
            raw={"source":"source.mp4","width":180,"height":320,"fps":24,"framing":"crop","source_has_visible_captions":False,"variants":[]}
            for i,style in enumerate(STYLES):
                raw["variants"].append({"name":style,"hypothesis":"Testing this distinct style","segments":[[i*.1,i*.1+1.5]],"style":style,"graphics":[{"start":0,"end":.7,"headline":"Creative edit","detail":"Original concept"},{"start":.75,"end":1.4,"headline":"A new scene","detail":"An authored graphic","anchor":"full","points":["First","Second","Third"]}],"sound_design":"sfx" if i==0 else "none"})
            plan=temp/"plan.json";plan.write_text(json.dumps(raw),encoding="utf-8")
            out=temp/"out"
            raw["source_has_visible_captions"]=True
            plan.write_text(json.dumps(raw),encoding="utf-8")
            blocked=subprocess.run([sys.executable,str(SCRIPTS/"reelvariants.py"),str(plan),"--out",str(out),"--dry-run"],capture_output=True,text=True)
            self.assertNotEqual(blocked.returncode,0)
            self.assertIn("no existing captions",blocked.stderr)
            raw["source_has_visible_captions"]=False
            plan.write_text(json.dumps(raw),encoding="utf-8")
            p=subprocess.run([sys.executable,str(SCRIPTS/"reelvariants.py"),str(plan),"--out",str(out)],capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr)
            report=json.loads((out/"report.json").read_text(encoding="utf-8"))
            self.assertEqual(len(report["variants"]),7)
            for i,item in enumerate(report["variants"]):
                self.assertEqual(item["style"],list(STYLES)[i])
                self.assertEqual(item["actual"]["style"],item["style"])
                self.assertEqual(item["actual"]["audio"],i==0)
                self.assertEqual((item["actual"]["width"],item["actual"]["height"]),(180,320))

    def test_source_audio_mix_captions_and_silence(self):
        with tempfile.TemporaryDirectory() as directory:
            temp=Path(directory); source=temp/"source.mp4"
            subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-f","lavfi","-i","color=c=blue:size=160x90:rate=24:duration=3","-f","lavfi","-i","anullsrc=r=48000:cl=stereo","-t","3","-c:v","libx264","-c:a","aac","-threads","2",str(source)],check=True)
            from reelvariants import probe
            result=silence_candidates(source,probe(source))
            self.assertEqual(result["status"],"ok")
            self.assertAlmostEqual(result["intervals"][0][1],3,delta=.1)
            data={"source":"source.mp4","width":180,"height":320,"fps":24,"source_has_visible_captions":False,"variants":[{"name":"expert","hypothesis":"One coherent idea","segments":[[0,1],[1.5,2.5]],"style":"expert-motion","graphics":[{"start":0,"end":1.5,"headline":"Смысл","anchor":"top"}],"captions":{"mode":"add","language":"ru","cues":[[0,1,"Проверка текста"]]},"sound_design":"bed"}]}
            (temp/"plan.json").write_text(json.dumps(data),encoding="utf-8")
            result=subprocess.run([sys.executable,str(SCRIPTS/"reelvariants.py"),str(temp/"plan.json"),"--out",str(temp/"out")],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            report=json.loads((temp/"out/report.json").read_text())
            self.assertTrue(report["variants"][0]["actual"]["audio"])
            self.assertEqual(report["variants"][0]["actual"]["caption_language"],"ru")
            self.assertEqual(report["variants"][0]["actual"]["sound_design"],"bed")

if __name__=="__main__":
    unittest.main()
