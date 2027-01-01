import sys
import unittest
import tempfile
from unittest.mock import patch
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
from datetime import date,timedelta

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"reelvariants"/"scripts"))
from rights import normalize_license,evaluate,remember
from jobs import main as jobs_main

CHANNEL="UC"+"a"*22
BASE={"video_id":"abcdefghijk","privacy":"public","license":"standard_youtube","channel_id":CHANNEL}
GRANT={"channel_id":CHANNEL,"confirmed":True,"edit":True,"download":True,"scope":"channel_original_public_uploads_only"}

class RightsTests(unittest.TestCase):
    def test_unknown_is_not_permission(self):
        self.assertEqual(normalize_license(None),"unknown")
        self.assertFalse(evaluate({**BASE,"license":"unknown"},{})["download_preapproved_for_public_originals"])
    def test_cc_reuse_is_not_download(self):
        self.assertEqual(normalize_license("creativeCommon"),"cc_by")
        row=evaluate({**BASE,"license":"cc_by"},{})
        self.assertTrue(row["edit_allowed_by_metadata_or_grant"])
        self.assertFalse(row["download_preapproved_for_public_originals"])
    def test_channel_scope_and_public_only(self):
        grants={CHANNEL:GRANT}
        self.assertTrue(evaluate(BASE,grants)["download_preapproved_for_public_originals"])
        self.assertFalse(evaluate({**BASE,"privacy":"unlisted"},grants)["download_preapproved_for_public_originals"])
        self.assertFalse(evaluate({**BASE,"channel_id":"UC"+"b"*22},grants)["download_preapproved_for_public_originals"])
    def test_expired_or_edit_only(self):
        past=(date.today()-timedelta(days=1)).isoformat()
        self.assertFalse(evaluate(BASE,{CHANNEL:{**GRANT,"expires":past}})["download_preapproved_for_public_originals"])
        self.assertFalse(evaluate(BASE,{CHANNEL:{**GRANT,"download":False}})["download_preapproved_for_public_originals"])
    def test_recorded_permission_requires_explicit_confirmation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"permissions.json"
            with patch("rights.metadata",return_value=BASE):
                with self.assertRaises(ValueError):
                    remember("https://youtu.be/abcdefghijk",path,"https://example.org/permission",False,True,True,False,None)
                self.assertFalse(path.exists())
                row=remember("https://youtu.be/abcdefghijk",path,"https://example.org/permission",True,True,True,False,None)
            self.assertTrue(row["download_preapproved_for_public_originals"])
            self.assertTrue(path.exists())

    def test_managed_import_uses_saved_grant(self):
        with patch("jobs.check",return_value={"download_preapproved_for_public_originals":False,"message":"Missing grant"}), patch("jobs.fetch") as acquire, redirect_stderr(StringIO()):
            self.assertEqual(jobs_main(["fetch","https://youtu.be/abcdefghijk","--use-saved-permissions"]),2)
            acquire.assert_not_called()
        with patch("jobs.check",return_value={"download_preapproved_for_public_originals":True}), patch("jobs.fetch",return_value={"state":"source_ready"}) as acquire, redirect_stdout(StringIO()):
            self.assertEqual(jobs_main(["fetch","https://youtu.be/abcdefghijk","--use-saved-permissions"]),0)
            self.assertTrue(acquire.call_args.args[4])

    def test_scope_confirmation(self):
        self.assertFalse(evaluate(BASE,{CHANNEL:{**GRANT,"confirmed":False}})["download_preapproved_for_public_originals"])
if __name__=="__main__":
    unittest.main()
