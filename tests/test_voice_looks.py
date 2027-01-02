import hashlib,json,sys,tempfile,unittest,subprocess
from pathlib import Path
from PIL import Image,ImageChops,ImageStat
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"reelvariants"/"scripts"))
import color_grade as cg
import typography as ty
import voiceover as vo
from voice_templates import validate
from voice_motion import CaptionTrack,Lucid
from audio_source import probe_audio
import reelvariants as rv
from reelvariants import probe
from captions import write_ass
import documentary_templates as dt

ROOT=Path(__file__).resolve().parents[1]
DEMO=ROOT/"examples"/"lucid-demo"

class TypographyGradeTests(unittest.TestCase):
    def test_all_bundled_fonts_and_kazakh_glyphs(self):
        data=json.loads((ty.FONT_DIR/"catalog.json").read_text(encoding="utf8"))
        self.assertEqual(len(data["files"]),10)
        for f in data["files"]:
            p=ty.FONT_DIR/f["file"]
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),f["sha256"])
            self.assertTrue((ty.FONT_DIR/f["license"]).is_file())
        for role in ty.ROLES:
            font=ty.get_font(role,36);unknown=font.getmask(chr(0x10FFFF))
            for ch in "ӘәҒғҚқҢңӨөҰұҮүҺһІіЁё":
                glyph=font.getmask(ch)
                self.assertGreater(glyph.size[0],0)
                self.assertNotEqual((glyph.size,bytes(glyph)),(unknown.size,bytes(unknown)),(role,ch))
    def test_grade_validation_identity_and_auto(self):
        self.assertEqual(cg.filter_chain(cg.validate({"profile":"none"})),"")
        self.assertEqual(cg.filter_chain(cg.validate({"profile":"premium","strength":0})),"")
        self.assertEqual(cg.validate({"profile":"auto"},"paper-archive")["profile"],"warm-documentary")
        self.assertIsNone(cg.validate(None))
        for x in [{"profile":";bad"},{"strength":5},{"brightness":.5},{"warmth":float("nan")},{"unexpected":1}]:
            with self.assertRaises(ValueError):cg.validate(x)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);base=p/"base.png";graded=p/"graded.png"
            for dst,spec in [(base,{"profile":"none"}),(graded,{"profile":"cinematic","strength":1})]:
                g=cg.filter_chain(cg.validate(spec))
                a=["ffmpeg","-v","error","-nostdin","-n","-f","lavfi","-i","testsrc2=s=320x180:r=24"]
                if g:a+=["-vf",g]
                subprocess.run(a+["-frames:v","1","-threads","2",str(dst)],check=True)
            with Image.open(base) as a,Image.open(graded) as b:
                self.assertGreater(sum(ImageStat.Stat(ImageChops.difference(a.convert("RGB"),b.convert("RGB"))).mean)/3,1)
    def test_color_grade_through_movie_render(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);source=p/"source.mp4"
            subprocess.run(["ffmpeg","-v","error","-nostdin","-n","-f","lavfi","-i","testsrc2=s=180x320:r=24:d=1.5","-an","-c:v","libx264","-threads","2",str(source)],check=True)
            plan={"source":source.name,"width":360,"height":640,"fps":24,"framing":"crop","variants":[{"name":"original","hypothesis":"original","segments":[[0,1.4]],"color_grade":{"profile":"none"}},{"name":"cinema","hypothesis":"grade","segments":[[0,1.4]],"color_grade":{"profile":"cinematic","strength":1}}]}
            f=p/"plan.json";f.write_text(json.dumps(plan),encoding="utf8")
            src,meta,settings=rv.load_plan(f,allow_same_cuts=True)
            images=[]
            for row in settings["variants"]:
                target=p/(row["name"]+".mp4")
                report=rv.render_one(src,meta,settings,row,target)
                self.assertEqual(report["color_grade"]["profile"],row["color_grade"]["profile"])
                shot=p/(row["name"]+".png")
                subprocess.run(["ffmpeg","-v","error","-nostdin","-n","-ss","0.65","-i",str(target),"-frames:v","1","-threads","2",str(shot)],check=True)
                with Image.open(shot) as im:images.append(im.convert("RGB"))
            self.assertGreater(sum(ImageStat.Stat(ImageChops.difference(*images)).mean)/3,1)

    def test_real_libass_bundled_caption_font(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);fonts=ty.prepare_ass_fonts(p);ass=p/"captions.ass"
            write_ass(ass,{"mode":"add","language":"kk","font":"clean","cues":[[0,.8,"Әр сөз маңызды."]]},[[0,1]],360,640)
            self.assertIn("Golos Text",ass.read_text(encoding="utf-8-sig"))
            log=subprocess.run(["ffmpeg","-v","verbose","-nostdin","-n","-f","lavfi","-i","color=c=white:s=360x640:r=24:d=1","-vf",f"ass=filename=captions.ass:fontsdir={fonts}","-frames:v","12","-threads","2","-f","null","-"],cwd=p,stderr=subprocess.PIPE,encoding="utf8",errors="replace",check=True).stderr
            self.assertIn("GolosText-Bold",log.replace(" ",""))

class VoiceOnlyTests(unittest.TestCase):
    def test_voice_default_demo_source_and_gallery(self):
        source,meta,words,assets,s=vo.read_plan(DEMO/"plan.json")
        self.assertTrue(probe_audio(source)["audio"])
        self.assertGreater(len(words),20)
        sc=s["variants"][0]["scenes"]
        self.assertEqual(sc[0]["start_frame"],0)
        self.assertEqual(len(sc),7)
        for a,b in zip(sc,sc[1:]):self.assertEqual(a["end_frame"],b["start_frame"])
        item=next(x for x in dt.catalog() if x["id"]=="lucid-voice")
        self.assertTrue(item["voice_only"]);self.assertTrue(item["ready"])
        info=probe(Path(item["preview"]));self.assertTrue(info["audio"])
        self.assertAlmostEqual(info["duration"],meta["duration"],delta=.12)
    def test_caption_word_highlight_timing(self):
        track=CaptionTrack([{"text":"Бір","start":0.0,"end":.5},{"text":"сөз.","start":.5,"end":1.0}])
        self.assertEqual(track.at(.2)[1],0)
        self.assertEqual(track.at(.7)[1],1)
        self.assertEqual(track.at(1.2),([], -1))
    def test_reject_missing_visual_coverage(self):
        good={"kind":"object","start":0,"end":1,"symbols":["idea"]}
        self.assertEqual(len(validate([good],1,24,{})),1)
        for raw,d in [([good],2),([{**good,"start":.2}],1),([{**good,"symbols":[]}],1),([good,{**good,"start":.9,"end":2}],2)]:
            with self.assertRaises(ValueError):validate(raw,d,24,{})
    def test_actual_voice_only_with_local_motion_insert(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);a=p/"speech.wav"
            subprocess.run(["ffmpeg","-v","error","-nostdin","-n","-i",str(DEMO/"voice.wav"),"-t","2.5","-vn","-c:a","pcm_s16le",str(a)],check=True)
            c=p/"insert.mp4"
            subprocess.run(["ffmpeg","-v","error","-nostdin","-n","-f","lavfi","-i","testsrc2=s=180x320:r=24:d=1.5","-an","-c:v","libx264","-threads","2",str(c)],check=True)
            words={"language":"ru","words":[{"text":"Одна","start":0,"end":.5},{"text":"озвучка","start":.5,"end":1.06},{"text":"может","start":1.06,"end":1.36},{"text":"стать","start":1.36,"end":1.7},{"text":"целым","start":1.7,"end":2.14},{"text":"роликом","start":2.14,"end":2.45}]}
            (p/"words.json").write_text(json.dumps(words),encoding="utf8")
            plan={"source":a.name,"words":"words.json","transcript_reviewed":True,"width":360,"height":640,"fps":24,"variants":[{"name":"one","scenes":[{"kind":"object","start":0,"end":1.25,"headline":"Озвучка","symbols":["mic"]},{"kind":"motion_insert","start":1.25,"end":2.5,"clip":c.name,"tone":"deep"}]}]}
            f=p/"plan.json";f.write_text(json.dumps(plan),encoding="utf8")
            self.assertEqual(vo.main(["render",str(f),"--out",str(p/"exports"),"--art-width","360"]),0)
            actual=probe(p/"exports"/"one.mp4")
            self.assertEqual((actual["width"],actual["height"]),(360,640));self.assertTrue(actual["audio"])
            self.assertAlmostEqual(actual["duration"],2.5,delta=.12)
if __name__=="__main__":unittest.main()
