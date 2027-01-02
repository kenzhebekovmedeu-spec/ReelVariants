import json,math,subprocess,sys,tempfile,unittest,wave
from pathlib import Path
from array import array
from PIL import Image,ImageChops
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'reelvariants'/'scripts'))
import production as prod
from voice_templates import validate
from voice_motion import Lucid,CaptionTrack
from audio_accents import reveal_cues,write_accents

class MotionSoundTests(unittest.TestCase):
    def test_real_checklist_and_exact_reveal_cues(self):
        raw=[{'kind':'checklist','start':0,'end':2.5,'headline':'Process','items':['Record','Edit','Export'],'symbols':['mic','cut','check'],'reveal_at':[.25,.9,1.6]}]
        sc=validate(raw,2.5,24,{})[0]
        p=Lucid(sc,360,{},CaptionTrack([]),[sc],[],2.5)
        a,b,c=(p.frame(t,t,2.5) for t in (.1,.6,2.0))
        self.assertIsNotNone(ImageChops.difference(a,b).getbbox())
        self.assertIsNotNone(ImageChops.difference(b,c).getbbox())
        cues=reveal_cues([sc],24,2.5,'checklist')
        self.assertEqual([c['frame'] for c in cues],[7,22,39])
        self.assertTrue(all(abs(c['time']*24-c['frame'])<1e-8 for c in cues))
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'effects.wav'; result=write_accents(f,2.5,cues)
            with wave.open(str(f),'rb') as r:
                s=array('h');s.frombytes(r.readframes(r.getnframes()));rate=r.getframerate()
            self.assertLess(max(abs(x) for x in s),3200)
            self.assertTrue(all(x==0 for x in s[:round(cues[0]['time']*rate)]))
            self.assertGreater(max(abs(x) for x in s[round(cues[0]['time']*rate):round(cues[0]['time']*rate)+800]),50)
            self.assertEqual(len(s),round(rate*2.5))
            self.assertEqual(len(result['cues']),3)
    def test_reveal_guard(self):
        raw={'kind':'checklist','start':0,'end':1,'headline':'Too dense','items':['A','B'],'reveal_at':[.2,.2]}
        with self.assertRaises(ValueError):validate([raw],1,24,{})
        self.assertEqual(reveal_cues([],24,2,'off'),[])

    def test_render_checklist_with_mixed_audio(self):
        from voiceover import read_plan,render
        from reelvariants import probe
        demo=Path(__file__).resolve().parents[1]/"examples"/"lucid-demo"
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            subprocess.run(["ffmpeg","-v","error","-i",str(demo/"voice.wav"),"-t","2.5","-c:a","pcm_s16le",str(p/"voice.wav")],check=True)
            (p/"words.json").write_text(json.dumps({"language":"ru","words":[w for w in json.loads((demo/"reviewed-words.json").read_text(encoding="utf-8"))["words"] if w["end"]<=2.5]}),encoding="utf8")
            raw={"source":"voice.wav","words":"words.json","transcript_reviewed":True,"width":360,"height":640,"fps":24,
                 "variants":[{"name":"real","scenes":[{"kind":"checklist","start":0,"end":2.5,"headline":"Из голоса — в ролик","items":["Голос","Сцена","Монтаж"],"reveal_at":[.25,.9,1.6]}]}]}
            (p/"plan.json").write_text(json.dumps(raw),encoding="utf8")
            src,meta,words,assets,settings=read_plan(p/"plan.json")
            v=settings["variants"][0];m=render(src,meta,words,assets,settings,v,p/"real.mp4",360)
            self.assertEqual(len(m["sound_effects"]["cues"]),3);self.assertTrue(m["audio"])
            self.assertAlmostEqual(m["duration"],2.5,delta=.1)
            self.assertTrue((p/"real-sfx.wav").is_file())

class ProductionTests(unittest.TestCase):
    def test_asset_report_and_cover_controlled_variable(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);f=p/'source.png';g=p/'duplicate.png'
            Image.new('RGB',(900,1600),'#8899aa').save(f);g.write_bytes(f.read_bytes())
            a=prod.asset_review([f,g],p/'review',540,960,2)
            self.assertEqual(a['candidates'][1]['duplicate_of'],'candidate-01')
            self.assertAlmostEqual(a['candidates'][0]['crop_retained'],1)
            self.assertTrue((p/'review'/'contact-sheet.jpg').is_file())
            m=prod.make_covers(f,0,'One clear idea',p/'covers',540)
            imgs=[Image.open(p/'covers'/r['file']).convert('RGB') for r in m['variants']]
            self.assertEqual(len(imgs),3);self.assertTrue(all(im.size==(540,960) for im in imgs))
            box=tuple(m['changed_region']);self.assertTrue(all(ImageChops.difference(imgs[0].crop((0,0,540,box[1])),im.crop((0,0,540,box[1]))).getbbox() is None for im in imgs[1:]))
            self.assertIsNotNone(ImageChops.difference(imgs[0],imgs[1]).getbbox())
            self.assertTrue(all(r['text_contrast']>=4.5 for r in m['variants']))
            with self.assertRaises(ValueError):prod.make_covers(f,0,'Do not overwrite',p/'covers',540)
    def test_video_audition_and_footage_handoff(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/"scene.mp4"
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=c=teal:s=320x180:r=24:d=2",
                            "-c:v","libx264","-pix_fmt","yuv420p","-threads","1",str(src)],check=True)
            a=prod.asset_review([src],p/"review",540,960,3)
            item=a["candidates"][0]
            self.assertEqual(len(item["sample_times"]),3)
            self.assertIn("heavy_crop_inspect_subject",item["flags"])
            self.assertIn("shorter_than_slot",item["flags"])
            self.assertIn("upscale_needed",item["flags"])
            self.assertEqual(len(prod.make_covers(src,.75,"Video cover",p/"covers",360)["variants"]),3)
            raw={"source":str(src),"width":360,"height":640,"fps":24,"variants":[{"name":"cut","hypothesis":"one clip","segments":[[.25,1.75]]}]}
            plan=p/"plan.json";plan.write_text(json.dumps(raw),encoding="utf8")
            result=prod.handoff(plan,p/"edit")
            self.assertEqual(result["engine"],"reelvariants")
            result_plan=json.loads((p/"edit"/"plan.json").read_text(encoding="utf8"))
            self.assertTrue(result_plan["source"].startswith("media/"))
            self.assertEqual(prod.digest(p/"edit"/result_plan["source"]),prod.digest(src))
            self.assertEqual(json.loads((p/"edit"/"timeline.json").read_text(encoding="utf8"))["variants"][0]["segments"],[[.25,1.75]])
            with self.assertRaises(ValueError):prod.asset_review(["https://example.com/video.mp4"],p/"nope")
            self.assertFalse((p/"nope").exists())
    def test_portable_voice_plan(self):
        demo=Path(__file__).resolve().parents[1]/'examples'/'lucid-demo'/'plan.json'
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);result=prod.handoff(demo,p/'editable')
            q=p/'editable'; self.assertTrue((q/'plan.json').is_file())
            raw=json.loads((q/'plan.json').read_text(encoding='utf8'))
            self.assertTrue((q/raw['source']).is_file());self.assertTrue((q/raw['words']).is_file())
            self.assertTrue((q/'timeline.json').is_file());self.assertTrue(result['portable'])
            from voiceover import read_plan
            read_plan(q/'plan.json')
            with self.assertRaises(ValueError):prod.handoff(demo,q)
if __name__=='__main__':unittest.main()
