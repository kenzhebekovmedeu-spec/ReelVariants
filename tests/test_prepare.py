import io, json, shutil, subprocess, sys, tempfile, unittest
from email.message import Message
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"reelvariants"/"scripts"))
from jobs import prepare
from direct_sources import direct_url, download_direct

class LinkPolicyTests(unittest.TestCase):
    def test_direct_links_require_precise_https_media_url(self):
        self.assertEqual(direct_url("https://example.org/own.mp4?sig=secret")[1],"https://example.org/own.mp4")
        for bad in ["http://example.org/own.mp4","https://u:p@example.org/a.mp4","https://127.0.0.1/a.mp4",
                    "https://example.org/watch","https://example.org:8080/own.mp4"]:
            with self.assertRaises(ValueError):direct_url(bad)
    def test_unknown_youtube_permission_stops_before_download(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            with patch("jobs.check",return_value={"download_preapproved_for_public_originals":False,"message":"No confirmed permission"}) as c, patch("jobs.fetch") as f:
                result=prepare("https://youtu.be/abcdefghijk",root/"jobs",root/"out",registry=root/"sources.json",grants=root/"grants.json")
                self.assertEqual(result["status"],"needs_source_permission")
                self.assertFalse((root/"jobs").exists())
                f.assert_not_called()
    def test_direct_link_needs_silent_or_speech_confirmation(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            with patch("jobs.download_direct") as d:
                for auth,silent,speech,audio in [(False,True,False,"visual-only"),(True,False,False,"visual-only"),(True,False,False,"original-speech")]:
                    with self.assertRaises(ValueError):
                        prepare("https://example.org/own.mp4",root/"jobs",root/"out",authorized=auth,silent_confirmed=silent,speech_confirmed=speech,audio_mode=audio)
                d.assert_not_called()

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
class PrepareTests(unittest.TestCase):
    def fixture(self,root):
        f=root/"owned.mp4"
        subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc2=size=160x90:r=24:d=2","-c:v","libx264","-threads","2",str(f)],check=True)
        return f
    def test_registered_source_requires_no_download_or_reconfirmation(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);fixture=self.fixture(root);reg=root/"sources.json"
            reg.write_text(json.dumps({"abcdefghijk":str(fixture)}))
            with patch("jobs.fetch") as f,patch("jobs.check") as c:
                res=prepare("https://youtu.be/abcdefghijk",root/"jobs",root/"out",registry=reg)
                self.assertEqual(res["origin"],"local_working_copy")
                self.assertEqual(Path(res["source_path"]).read_bytes(),fixture.read_bytes())
                f.assert_not_called();c.assert_not_called()
    def test_direct_transfer_writes_exact_bytes_and_rejects_html(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);fixture=self.fixture(root);payload=fixture.read_bytes()
            def response(content_type):
                r=io.BytesIO(payload);r.headers=Message();r.headers["Content-Type"]=content_type
                r.headers["Content-Length"]=str(len(payload));return r
            folder=root/"accept";folder.mkdir()
            with patch("direct_sources.public_host"),patch("direct_sources.build_opener") as op:
                op.return_value.open.return_value=response("video/mp4")
                result=download_direct("https://example.org/owned.mp4",folder)
                self.assertEqual(result.read_bytes(),payload)
            blocked=root/"blocked";blocked.mkdir()
            with patch("direct_sources.public_host"),patch("direct_sources.build_opener") as op:
                op.return_value.open.return_value=response("text/html")
                with self.assertRaises(ValueError):download_direct("https://example.org/owned.mp4",blocked)
                self.assertEqual(list(blocked.iterdir()),[])
    def test_direct_prepare_manages_verified_actual_file(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);fixture=self.fixture(root)
            def download(url,folder):
                dest=folder/"source.mp4";shutil.copyfile(fixture,dest);return dest
            with patch("jobs.download_direct",side_effect=download):
                res=prepare("https://example.org/owned.mp4?secret=abc",root/"jobs",root/"out",authorized=True,silent_confirmed=True)
            self.assertEqual(res["origin"],"authorized_direct_download")
            self.assertEqual(res["provenance"]["source_url"],"https://example.org/owned.mp4")
            self.assertNotIn("secret",json.dumps(res))
            self.assertTrue(Path(res["source_path"]).is_file())
            self.assertEqual(res["state"],"source_ready")

if __name__=="__main__":unittest.main()