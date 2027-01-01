import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"reelvariants"/"scripts"))
from jobs import fetch_command, fetch, stage, finish

class ImportTests(unittest.TestCase):
    def test_visual_only_no_audio(self):
        cmd=fetch_command("https://youtu.be/abcdefghijk?si=abc",Path("example"),"visual-only")
        self.assertIn("bv[acodec=none][ext=mp4][height<=1080]/bv[acodec=none][height<=1080]",cmd)
        self.assertIn("--no-cookies",cmd)
        self.assertIn("--no-cookie"+"s-from-browser",cmd)
        self.assertEqual(cmd[-1],"https://www.youtube.com/watch?v=abcdefghijk")

    def test_requires_permission_and_speech_confirmation(self):
        with self.assertRaises(ValueError):
            fetch("https://youtu.be/abcdefghijk",Path("unused"),Path("exports"),"visual-only",False,False)
        with self.assertRaises(ValueError):
            fetch("https://youtu.be/abcdefghijk",Path("unused"),Path("exports"),"original-speech",True,False)

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
class CleanupTests(unittest.TestCase):
    def test_managed_import_with_synthetic_downloader(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            fixture=root/"fixture.mp4"
            subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-f","lavfi","-i","testsrc2=size=160x90:rate=24:duration=2","-c:v","libx264","-threads","2",str(fixture)],check=True)
            def fake_download(command):
                dest=Path(command[command.index("--output")+1]).parent/"source.mp4"
                shutil.copyfile(fixture,dest)
                return ""
            with patch("jobs.shutil.which",return_value="present"), patch("jobs.run",side_effect=fake_download):
                job=fetch("https://youtu.be/abcdefghijk",root/"jobs",root/"exports","visual-only",True,False)
            self.assertTrue(Path(job["source_path"]).is_file())
            self.assertEqual(job["origin"],"authorized_youtube_download")
            self.assertEqual(job["provenance"]["audio_mode"],"visual-only")

    def test_approval_gates_only_working_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); original=root/"original.mp4"
            subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-f","lavfi","-i","testsrc2=size=160x90:rate=24:duration=3","-c:v","libx264","-threads","2",str(original)],check=True)
            job=stage(original,root/"jobs",root/"exports")
            source=Path(job["source_path"])
            plan=root/"plan.json"
            plan.write_text(json.dumps({"source":str(source),"width":180,"height":320,"fps":24,"variants":[
                {"name":"a","hypothesis":"Example 1","segments":[[0,1]]},
                {"name":"b","hypothesis":"Example 2","segments":[[1,2]]},
                {"name":"c","hypothesis":"Example 3","segments":[[2,3]]}]}),encoding="utf-8")
            with self.assertRaises(ValueError):
                finish(job["id"],root/"jobs",False)
            self.assertTrue(source.exists())
            with self.assertRaises(OSError):
                finish(job["id"],root/"jobs",True)
            subprocess.run([sys.executable,str(ROOT/"reelvariants"/"scripts"/"reelvariants.py"),str(plan),"--out",job["output"]],check=True,capture_output=True)
            trashed=root/"mock-trash"
            with patch("jobs.recycle_file",side_effect=lambda p: p.rename(trashed)):
                result=finish(job["id"],root/"jobs",True)
            self.assertEqual(result["state"],"source_recycled")
            self.assertTrue(original.exists())
            self.assertTrue(trashed.exists())
            self.assertEqual(len(list(Path(job["output"]).glob("*.mp4"))),3)

if __name__=="__main__":
    unittest.main()
