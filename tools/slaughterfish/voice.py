"""Record the narration with ElevenLabs. Paid: about $0.08 per 1,000 characters.

Run: python tools/slaughterfish/voice.py            lists the voice and the characters it would use, and spends nothing
     python tools/slaughterfish/voice.py buy        records every line that has no file yet
Writes pipeline/slaughterfish/voice/<line>.mp3 and logs each paid call in spend.jsonl. Stops at LIMIT.
"""

import datetime
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "gate-study"))
from local_keys import get_key  # noqa: E402

API, VOICE, RATE, LIMIT = "https://api.elevenlabs.io/v1", "George", 0.08 / 1000, 0.04
OUT, LOG = ROOT / "pipeline/slaughterfish/voice", ROOT / "pipeline/slaughterfish/spend.jsonl"
LINES = {  # The script the user approved, in the order it is heard
    "1": "Whiterun's waters are full of life.",
    "2": "Slaughterfish eat all of it. Even their own.",
    "3": "True to its name, it has one thing on its mind. Unyielding. Unrelenting.",
    "4": "Slaughter.",
    "5": "It can strike in one tenth of the blink of an eye.",
    "6": "Now it turns the smaller one head first.",
    "7": "It can swim three times as fast as a bear.",
    "8": "So can they.",
    "9": "Folk say it's teeming with slaughterfish.",
}


def ask(path, body=None):
    data = json.dumps(body).encode() if body else None
    head = {"xi-api-key": get_key("ELEVENLABS_API_KEY"), "Content-Type": "application/json"}
    with urllib.request.urlopen(urllib.request.Request(API + path, data, head), timeout=90) as r:
        return r.read()


if __name__ == "__main__":
    voice = next(v for v in json.loads(ask("/voices"))["voices"] if v["name"].split(" ")[0] == VOICE)
    print("VOICE", voice["name"], voice["voice_id"])
    OUT.mkdir(parents=True, exist_ok=True)
    todo = [k for k in LINES if not (OUT / f"{k}.mp3").exists()]
    print("TO RECORD", todo, sum(len(LINES[k]) for k in todo), "characters")
    if sys.argv[1:] == ["buy"]:
        names = list(LINES)
        for k in todo:
            rows = [json.loads(q) for q in LOG.read_text(encoding="utf-8").splitlines()]
            spent = sum(q.get("listed_usd", 0) for q in rows if q.get("service") == "elevenlabs")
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
