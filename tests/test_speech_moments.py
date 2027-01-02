import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"reelvariants"/"scripts"))
from speech_moments import normalize_words, shortlist, choose, make_clip_plan

class SpeechMomentsTests(unittest.TestCase):
    def fixture(self):
        words=[]
        for i in range(7):
            for j in range(10):
                start=i*10+j*.7
                words.append({"w":f"word{j}"+("." if j==9 else ""), "s":start, "e":start+.45})
        return words
    def test_complete_nonoverlapping_moments_across_full_source(self):
        words=normalize_words(self.fixture(),70)
        rows=shortlist(words,70,12,25,16)
        picks=choose(rows,3)
        self.assertEqual(len(picks),3)
        self.assertEqual(len({p["start"] for p in picks}),3)
        for p in picks:
            self.assertTrue(p["text"].endswith("."))
            self.assertTrue(12<=p["end"]-p["start"]<=25)
        by_time=sorted(picks,key=lambda p:p["start"])
        self.assertTrue(all(a["end"]<=b["start"] for a,b in zip(by_time,by_time[1:])))
        self.assertGreater(by_time[-1]["start"],25)
    def test_does_not_fabricate_clips_when_insufficient(self):
        words=normalize_words([{"text":"hello.","start":1,"end":2}],10)
        self.assertEqual(shortlist(words,10,5,10,8),[])
        self.assertEqual(choose([],3),[])
    def test_bad_timestamps_rejected(self):
        for bad in [[{"w":"a","s":4,"e":3}], [{"w":"a","s":0,"e":15}], [{"w":"a","s":float("nan"),"e":2}]]:
            with self.assertRaises(ValueError):
                normalize_words(bad,10)
    def test_selection_optimizes_count_not_one_overlapping_high_score(self):
        rows=[{"start":0,"end":30,"score":9},{"start":0,"end":10,"score":5},{"start":10,"end":20,"score":5},{"start":20,"end":30,"score":5}]
        self.assertEqual(len(choose(rows,3)),3)
    def test_plan_preserves_exact_caption_policy(self):
        words=normalize_words(self.fixture(),70)
        picks=choose(shortlist(words,70,12,25,16),3)
        plan=make_clip_plan(Path("source.mp4"),picks,language="ru")
        self.assertEqual(plan["framing"],"smart")
        self.assertIsNone(plan["source_has_visible_captions"])
        self.assertNotIn("captions",plan["variants"][0])
        self.assertEqual(len(plan["variants"]),3)

if __name__=="__main__": unittest.main()