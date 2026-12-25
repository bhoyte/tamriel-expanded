"""Record the narration with ElevenLabs. Paid: about $0.08 per 1,000 characters.

Run: python tools/skeever/voice.py            lists the voice and the characters it would use, and spends nothing
     python tools/skeever/voice.py buy        records every line that has no file yet
Writes pipeline/skeever/voice/<line>.mp3 and logs each paid call in spend.jsonl. Stops at LIMIT.
"""

import datetime
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "gate-study"))
from local_keys import get_key  # noqa: E402

API, VOICE, RATE, LIMIT = "https://api.elevenlabs.io/v1", "George", 0.08 / 1000, 0.25
OUT, LOG = ROOT / "pipeline/skeever/voice", ROOT / "pipeline/skeever/spend.jsonl"
LINES = {  # The script the user approved, in the order it is heard
    "1": "They say skeevers can't stand the cold. Look behind the barrels.",
    "2": "Eyes still shut, they fight the cold together. Each one burrows in, and they keep trading places.",
    "3": "One slips clear of the warmth. Out here, heat drains fast.",
    "4": "To us, silence. Above our hearing, a cold pup is calling.",
    "5": "She lifts its nape. It tucks for the ride.",
    "6": "Skyrim calls them pests. In the cold, all they have is each other.",
}


def ask(path, body=None):
    data = json.dumps(body).encode() if body else None
    head = {"xi-api-key": get_key("ELEVENLABS_API_KEY"), "Content-Type": "application/json"}
    with urllib.request.urlopen(urllib.request.Request(API + path, data, head), timeout=90) as r:
        return r.read()


voice = next(v for v in json.loads(ask("/voices"))["voices"] if v["name"].split(" ")[0] == VOICE)
print("VOICE", voice["name"], voice["voice_id"])
OUT.mkdir(parents=True, exist_ok=True)
todo = [k for k in LINES if not (OUT / f"{k}.mp3").exists()]
print("TO RECORD", todo, sum(len(LINES[k]) for k in todo), "characters")
if sys.argv[1:] == ["buy"]:
    names = list(LINES)
    for k in todo:
        rows = [json.loads(q) for q in LOG.read_text(encoding="utf-8").splitlines()]
        spent = sum(q.get("listed_usd", 0) for q in rows if q["service"] == "elevenlabs")
        cost = len(LINES[k]) * RATE
        if spent + cost > LIMIT:
            sys.exit(f"STOP: ${spent:.2f} spent, limit ${LIMIT:.2f}")
        i = names.index(k)
        sound = ask(f"/text-to-speech/{voice['voice_id']}?output_format=mp3_44100_128", {
            "text": LINES[k], "model_id": "eleven_multilingual_v2",
            "previous_text": LINES[names[i - 1]] if i else None, "next_text": LINES[names[i + 1]] if i + 1 < len(names) else None,
            "voice_settings": {"stability": 0.55, "similarity_boost": 0.8, "style": 0.1, "speed": 0.92}})
        (OUT / f"{k}.mp3").write_bytes(sound)
        with LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"at": datetime.datetime.now().isoformat(timespec="seconds"), "service": "elevenlabs", "what": f"line {k}, {len(LINES[k])} characters", "listed_usd": round(cost, 4)}) + "\n")
        print("RECORDED", k, len(sound))
