import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
CLI=ROOT/"reelvariants"/"scripts"/"reelvariants.py"
sys.path.insert(0,str(CLI.parent))
from framing import border_region, motion_focus
from captions import read_caption_plan,remap
from highlights import make_plan

class AnalysisTests(unittest.TestCase):
    def test_black_borders(self):
        w,h=96,54
        data=bytes(0 if y<9 or y>=45 else 120 for y in range(h) for x in range(w))
        self.assertEqual(border_region([data,data,data]),(0,9,96,45))
    def test_motion_focus_valid(self):
        w,h=96,54
        frames=[]
        for x0 in (68,72,76,80,84,80):
            frames.append(bytes(230 if x0<=x<x0+6 and 16<=y<33 else 70 for y in range(h) for x in range(w)))
        x,y,method=motion_focus(frames,(0,0,w,h))
        self.assertGreater(x,.65);self.assertEqual(method,"motion-heuristic")
    def test_caption_guard_and_segment_mapping(self):
        item={"captions":{"mode":"add","language":"kk","cues":[[1,2,"Сәлем"] ]}}
        for state in (True,None):
            with self.assertRaises(ValueError):read_caption_plan(item,{"duration":10,"subtitle_tracks":[]},state)
        with self.assertRaises(ValueError):read_caption_plan(item,{"duration":10,"subtitle_tracks":[{"index":2}]},False)
        spec=read_caption_plan(item,{"duration":10,"subtitle_tracks":[]},False)
        self.assertEqual(remap(spec["cues"],[(4,5),(1,2)]),[(1,2,"Сәлем")])
    def test_dynamic_cuts_preserved(self):
        data={"candidates":[{"start":0,"end":40,"template":"story","hook":4,"context":4,"payoff":5,"evidence":"Observed","hypothesis":"Remove pauses","segments":[[0,10],[20,40]]}]}
        result=make_plan(data,Path("demo.mp4"),60,count=1,min_duration=30,max_duration=30)
        self.assertEqual(result["variants"][0]["segments"],[[0,10],[20,40]])

    def test_funny_goal_supported(self):
        def c(a,h):return {"start":a,"end":a+15,"template":"comedy","hook":4,"context":4,"payoff":4,"evidence":"Observed","hypothesis":"Funny segment","humor":h,"humor_evidence":"Observed punchline"}
        result=make_plan({"goal":"funny","candidates":[c(0,1),c(25,5)]},Path("demo.mp4"),60,count=1)
        self.assertEqual(result["variants"][0]["segments"],[[25.0,40.0]])

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
class VideoTests(unittest.TestCase):
    def test_blurred_background_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);src=root/"blue.mp4"
            subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-f","lavfi","-i","color=c=blue:size=320x180:rate=24:duration=2","-c:v","libx264","-threads","2",str(src)],check=True)
            plan=root/"plan.json"
            plan.write_text(json.dumps({"source":"blue.mp4","width":180,"height":320,"fps":24,"framing":"blur","variants":[{"name":"wide","hypothesis":"Keep whole frame","segments":[[0,2]]}]}),encoding="utf-8")
            r=subprocess.run([sys.executable,str(CLI),str(plan),"--out",str(root/"out")],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr)
            frame=subprocess.run(["ffmpeg","-v","error","-ss","0.5","-i",str(root/"out/wide.mp4"),"-frames:v","1","-vf","format=rgb24","-threads","1","-f","rawvideo","pipe:1"],check=True,capture_output=True).stdout
            self.assertGreater(frame[2],150)

    def test_default_fill_and_caption_burn(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);src=root/"blue.mp4"
            subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-f","lavfi","-i","color=c=blue:size=320x180:rate=24:duration=4","-c:v","libx264","-threads","2",str(src)],check=True)
            plan=root/"plan.json"
            data={"source":"blue.mp4","width":180,"height":320,"fps":24,"source_has_visible_captions":False,"variants":[
                {"name":"full","hypothesis":"Full bleed","segments":[[0,2]]},
                {"name":"caption","hypothesis":"Spanish audience","segments":[[2,4]],"captions":{"mode":"add","language":"es","cues":[[2,4,"Hola mundo"]]}}]}
            plan.write_text(json.dumps(data),encoding="utf-8")
            result=subprocess.run([sys.executable,str(CLI),str(plan),"--out",str(root/"out")],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            report=json.loads((root/"out/report.json").read_text())
            self.assertEqual(report["settings"]["framing"],"auto")
            self.assertEqual(report["variants"][1]["actual"]["caption_language"],"es")
            def frame(name):
                return subprocess.run(["ffmpeg","-v","error","-ss","0.5","-i",str(root/"out"/name),"-frames:v","1","-vf","format=rgb24","-threads","1","-f","rawvideo","pipe:1"],check=True,capture_output=True).stdout
            a,b=frame("full.mp4"),frame("caption.mp4")
            for i in (0,179*3,319*180*3,(320*180-1)*3):
                self.assertGreater(a[i+2],150)
            self.assertGreater(sum(abs(x-y)>80 for x,y in zip(a,b)),100)
if __name__=="__main__":
    unittest.main()
