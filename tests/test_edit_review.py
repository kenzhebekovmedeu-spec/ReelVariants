import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"reelvariants"/"scripts"))
from edit_review import candidates

def words(texts, start=0):
    return [{"text":x,"start":start+i*.3,"end":start+i*.3+.22} for i,x in enumerate(texts)]

class ReviewTests(unittest.TestCase):
    def test_unicode_repeat_is_review_only(self):
        rows=candidates(words(["Это","это","наша","история."]))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["kind"],"repeated_word")
        self.assertFalse(rows[0]["approved"])
        self.assertEqual(rows[0]["remove"],"Это")
    def test_adjacent_retake_and_no_intervening_content(self):
        a=words(["Сначала","мы","открываем","проект."])
        b=words(["Сначала","мы","открываем","проект."],2)
        rows=candidates(a+b)
        self.assertTrue(any(r["kind"]=="possible_retake" for r in rows))
        middle=words(["Но","это","важное","условие."],2)
        rows=candidates(a+middle+words(["Сначала","мы","открываем","проект."],4))
        self.assertFalse(any(r["kind"]=="possible_retake" for r in rows))
    def test_clean_and_emphatic_speech(self):
        self.assertEqual(candidates(words(["Сегодня","я","покажу","идею."])),[])
        rows=candidates(words(["Нет,","нет,","так","нельзя."]))
        self.assertTrue(rows and all(not r["approved"] for r in rows))
    def test_explicit_kazakh(self):
        self.assertTrue(candidates(words(["Бүгін","бүгін","сабақ","басталады."])))
    def test_overlap_does_not_propose_unsafe_cut(self):
        self.assertEqual(candidates([{"text":"Да","start":0,"end":.5},{"text":"да","start":.2,"end":.6}]),[])
