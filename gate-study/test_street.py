"""Offline tests for the single-shot experiment. No real API calls."""
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import street


class StreetTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        patch_out = patch.object(street, "OUT", self.out)
        patch_out.start()
        self.addCleanup(patch_out.stop)
        patch_net = patch("urllib.request.urlopen",side_effect=AssertionError("Offline tests only"))
        patch_net.start()
        self.addCleanup(patch_net.stop)
        for name in ("start.png","end.png"):
            (self.out/name).write_bytes(b"\x89PNG\r\n\x1a\n" + b"0"*8 +
                                        b"\0\0\x07\x80\0\0\x04\x38" + name.encode())

    def test_changed_frame_invalidates_plan(self):
        _,code,_ = street.plan()
        with (self.out/"start.png").open("ab") as f:
            f.write(b"changed")
        with self.assertRaises(SystemExit):
            street.submit(code)

    def test_request_and_download(self):
        _,code,_ = street.plan()
        with patch.object(street,"upload",side_effect=["https://example.org/a","https://example.org/b"]), \
             patch.object(street,"call",return_value={"request_id":"demo-42"}) as api:
            street.submit(code)
            model, body = api.call_args.args
            self.assertEqual(model,street.MODEL)
            self.assertEqual(body["first_frame_url"],"https://example.org/a")
            self.assertEqual(body["last_frame_url"],"https://example.org/b")
            self.assertEqual((body["mode"],body["duration"],body["sound"]),("std",10,"off"))
            with self.assertRaises(SystemExit):
                street.submit(code)
            self.assertEqual(api.call_count,1)
            api.return_value = {"status":"in_progress"}
            street.sync()
            self.assertFalse((self.out/"street.mp4").exists())
            api.return_value = {"status":"completed","video":{"url":"https://example.org/clip"}}
            with patch("urllib.request.urlopen",return_value=BytesIO(b"clip")):
                street.sync()
            api.assert_called_with("requests/demo-42/status")
            self.assertEqual((self.out/"street.mp4").read_bytes(),b"clip")

    def test_uncertain_billing(self):
        _,code,_ = street.plan()
        with patch.object(street,"upload",return_value="https://example.org/plate"), \
             patch.object(street,"call",side_effect=TimeoutError) as api:
            with self.assertRaises(TimeoutError):
                street.submit(code)
            with self.assertRaises(SystemExit):
                street.submit(code)
            self.assertEqual(api.call_count,1)
            self.assertIn("uncertain",json.loads((self.out/"job.json").read_text())["state"])

if __name__=="__main__":
    unittest.main()
