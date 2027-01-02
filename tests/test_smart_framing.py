import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"reelvariants"/"scripts"))
from smart_framing import focus_from_faces, choose_layout, shot_boundaries

class SmartFramingTests(unittest.TestCase):
    def test_repeatable_face_focus(self):
        faces=[[(.67,.25,.18,.42)],[(.69,.27,.18,.4)],[],[(.68,.25,.17,.41)]]
        result=focus_from_faces(faces,(0,0,1,1),16/9,9/16)
        self.assertGreater(result["focus_x"],.7)
        self.assertEqual(result["method"],"face-median")
        self.assertEqual(result["layout"],"crop")
    def test_distant_faces_keep_context(self):
        faces=[[(.05,.2,.13,.3),(.75,.2,.13,.3)]]*4
        self.assertEqual(focus_from_faces(faces,(0,0,1,1),16/9,9/16)["layout"],"blur")
    def test_no_face_slide_or_motion_and_portrait(self):
        info={"focus_x":.5,"focus_y":.5,"method":"center-fallback","region":[0,0,1,1]}
        self.assertEqual(choose_layout(info,None,16/9,9/16,True)["layout"],"blur")
        self.assertEqual(choose_layout(info,None,9/16,9/16,True)["layout"],"crop")
        self.assertEqual(choose_layout(info,None,16/9,9/16,False)["layout"],"crop")
        self.assertEqual(choose_layout({**info,"method":"motion-heuristic"},None,16/9,9/16,True)["layout"],"crop")
    def test_scene_cut_duration_and_short_shot_limits(self):
        shots=shot_boundaries([.1,.9,1.0,2.5,4.9,19],5)
        self.assertEqual(shots[0][0],0)
        self.assertEqual(shots[-1][1],5)
        self.assertTrue(all(b-a>=.7 for a,b in shots))
        self.assertEqual(sum(b-a for a,b in shots),5)

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
class SmartRenderTests(unittest.TestCase):
    def test_multishot_render_preserves_timing_and_voice(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);source=root/"source.mp4"
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=red:size=320x180:r=24:d=2",
                "-f","lavfi","-i","color=blue:size=320x180:r=24:d=2","-f","lavfi","-i","anullsrc=r=48000:cl=stereo",
                "-filter_complex","[0:v][1:v]concat=n=2:v=1:a=0[v]","-map","[v]","-map","2:a","-t","4",
                "-c:v","libx264","-threads","2","-c:a","aac",str(source)],check=True)
            plan=root/"plan.json"
            plan.write_text(json.dumps({"source":"source.mp4","width":180,"height":320,"fps":24,
                "framing":"smart","variants":[{"name":"smart","hypothesis":"Two shots","segments":[[0,4]]}]}),encoding="utf-8")
            cli=Path(__file__).resolve().parents[1]/"reelvariants"/"scripts"/"reelvariants.py"
            r=subprocess.run([sys.executable,str(cli),str(plan),"--out",str(root/"out")],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr)
            actual=json.loads((root/"out/report.json").read_text())["variants"][0]["actual"]
            self.assertTrue(actual["audio"])
            self.assertAlmostEqual(actual["duration"],4,delta=.12)
            self.assertEqual(len(actual["reframe"]),2)
            self.assertEqual(actual["width"],180)
            self.assertEqual(actual["height"],320)
if __name__=="__main__":unittest.main()