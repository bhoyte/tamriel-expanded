"""Generate local timing audio with the Windows desktop voice."""
import json
from pathlib import Path
import win32com.client as com

root = Path(__file__).resolve().parent
(root / "out").mkdir(exist_ok=True)
voice = com.Dispatch("SAPI.SpVoice")
token = com.Dispatch("SAPI.SpObjectToken")
token.SetId(r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech\Voices\Tokens\TTS_MS_EN-US_DAVID_11.0")
voice.Voice = token
voice.Rate = 0
for shot in json.loads((root / "shots.json").read_text()):
    stream = com.Dispatch("SAPI.SpFileStream")
    stream.Open(str(root / "out" / (shot["id"] + ".wav")), 3)
    try:
        voice.AudioOutputStream = stream
        voice.Speak(shot["line"])
    finally:
        stream.Close()
