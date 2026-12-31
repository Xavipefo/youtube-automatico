import tempfile
import unittest
from pathlib import Path
from report_auth import sign,verify,digest

class ReportAuthTests(unittest.TestCase):
    def test_tampering(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"video.mp4"
            p.write_bytes(b"fixture")
            key=b"x"*32
            r={"status":"QUARANTINE","publish":False,"video_sha256":digest(p)}
            e=sign(r,p,key)
            self.assertTrue(verify(e,p,key))
            with self.assertRaises(ValueError):
                verify(e,p,b"y"*32)
            r["extra"]="changed"
            with self.assertRaises(ValueError):
                verify(e,p,key)
            r.pop("extra")
            p.write_bytes(b"modified")
            with self.assertRaises(ValueError):
                verify(e,p,key)
    def test_no_release(self):
        with self.assertRaises(ValueError):
            sign({"status":"RELEASE_APPROVED","publish":True},"unused",b"x"*32)
