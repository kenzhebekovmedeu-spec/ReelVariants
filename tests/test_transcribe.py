import sys, unittest
from pathlib import Path
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"reelvariants"/"scripts"))
from transcribe import collect_words

class TranscribeTests(unittest.TestCase):
    def test_multilingual_words_and_confidence(self):
        segs=[NS(words=[NS(word=" Привет",start=.2,end=.6,probability=.9),
                         NS(word=" мир.",start=.7,end=1.1,probability=.8)])]
        result=collect_words(segs,NS(language="ru",language_probability=.99),2)
        self.assertEqual(result["language"],"ru")
        self.assertEqual(result["words"][0]["text"],"Привет")
        self.assertEqual(result["words"][1]["end"],1.1)
        self.assertEqual(result["words"][0]["confidence"],.9)
    def test_no_speech_is_not_a_transcript(self):
        with self.assertRaises(ValueError):
            collect_words([],NS(language="kk",language_probability=.1),2)
if __name__=="__main__":unittest.main()