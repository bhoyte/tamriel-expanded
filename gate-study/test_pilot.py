"""Exercise generation safeguards without reading credentials or sending traffic."""
import unittest
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory
import subprocess

import pilot


class PilotTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        for key,value in [("OUT",self.folder),("VOICE",self.folder/"voices")]:
            change = patch.object(pilot,key,value)
            change.start()
            self.addCleanup(change.stop)
        net = patch("urllib.request.urlopen",side_effect=AssertionError("Offline test"))
        net.start()
        self.addCleanup(net.stop)

    def test_probe(self):
        with patch("street.call",return_value={"upload_url":"do-not-log"}), \
                patch("pilot.eleven",return_value={"character_limit":12345}), \
                patch("pilot.subprocess.run",return_value=subprocess.CompletedProcess([],0)):
            self.assertEqual(list(pilot.check().values()),["OK"]*3)
        report = (self.folder/"connections.json").read_text()
        self.assertNotIn("12345",report)
        self.assertNotIn("do-not-log",report)

    def test_timeout_no_retry(self):
        with patch("pilot.eleven",side_effect=TimeoutError) as api:
            with self.assertRaises(TimeoutError):
                pilot.voice_line(0)
            with self.assertRaises(SystemExit):
                pilot.voice_line(0)
            api.assert_called_once()

    def test_audio_roundtrip(self):
        audio = subprocess.check_output(["ffmpeg","-v","error","-f","lavfi","-i",
            "sine=frequency=330:duration=7.5","-f","mp3","-"])
        with patch("pilot.eleven",return_value=audio) as api:
            pilot.voice_line(0)
            pilot.voice_line(0)
            self.assertTrue((self.folder/"voices"/"01.wav").is_file())
            api.assert_called_once()

    def test_no_consent(self):
        frames = self.folder/"frames"
        frames.mkdir()
        (frames/"f_0720.png").touch()
        with patch("builtins.input",return_value=""),patch("street.submit") as pay, \
            patch("street.plan",return_value=({"arguments":{"prompt":"test"}},"abc",[])):
            pilot.live({"ElevenLabs":"OK","Higgsfield":"OK"})
            pay.assert_not_called()

    def test_terminal_failure(self):
        with patch("street.sync",return_value="failed"):
            with self.assertRaises(SystemExit):
                pilot.ready_video()
