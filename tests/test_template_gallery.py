import sys,tempfile,unittest
from html.parser import HTMLParser
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"reelvariants"/"scripts"))
import documentary_templates as dt
import motion3d as motion

class GalleryHTML(HTMLParser):
    def __init__(self):super().__init__();self.choices=[];self.images=[];self.groups=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="button" and "data-select" in a:self.choices.append(a["data-select"])
        if tag=="img":self.images.append(a["src"])
        if tag=="article":self.groups.append(a.get("data-group"))

class TemplateCoverTests(unittest.TestCase):
    def test_all_cards_have_actual_cover_files_and_source_frames(self):
        ids=[]
        for r in dt.catalog():
            self.assertTrue(r["ready"])
            ids.append(r["id"])
            with Image.open(r["cover"]) as im:
                im.load();self.assertEqual(im.size,(1280,800))
        for r in motion.rows():
            ids.append(r["id"])
            self.assertTrue(r["card_description"])
            self.assertTrue(r["ru_description"])
            with Image.open(motion.BUNDLE/r["cover"]) as im:
                im.load();self.assertEqual(im.size,(1280,800))
            for p in r["cover_frames"]:
                self.assertGreaterEqual(p["time"],0)
                self.assertLessEqual(p["time"],r["duration"]+.001)
                with Image.open(motion.BUNDLE/p["file"]) as im:
                    im.load();self.assertEqual(im.size,(r["width"]//2,r["height"]//2))
        self.assertEqual(len(ids),31)
        self.assertEqual(len(set(ids)),31)

    def test_picture_first_gallery_copies_every_card(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"catalog"
            page=dt.make_gallery(out,"tech","ru")
            parser=GalleryHTML();parser.feed(page.read_text(encoding="utf8"))
            self.assertEqual(parser.groups.count("studio"),6)
            self.assertEqual(parser.groups.count("motion"),25)
            self.assertEqual(set(parser.choices),{r["id"] for r in dt.catalog()}|{r["id"] for r in motion.rows()})
            self.assertEqual(len(list((out/"covers").glob("*.jpg"))),31)
            for name in parser.images:self.assertTrue((out/name).is_file())
            for row in dt.catalog():
                self.assertEqual((out/"covers"/(row["id"]+".jpg")).read_bytes(),Path(row["cover"]).read_bytes())
            for row in motion.rows():
                self.assertEqual((out/"covers"/(row["id"]+".jpg")).read_bytes(),(motion.BUNDLE/row["cover"]).read_bytes())
            self.assertEqual(len(list(out.glob("*.mp4"))),6)
            with self.assertRaises(ValueError):dt.make_gallery(out,"tech","ru")

    def test_live_gallery_links_every_cover(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"catalog.json").write_bytes((motion.BUNDLE/"catalog.json").read_bytes())
            motion.gallery(root)
            page=(root/"Gallery.html").read_text(encoding="utf8")
            for row in motion.rows():
                self.assertIn('src="'+row["cover"]+'"',page)
                self.assertIn('data-id="'+row["id"]+'"',page)

if __name__=="__main__":unittest.main()
