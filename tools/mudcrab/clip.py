"""Order one paid video clip from two rendered frames, once.

python -m tools.mudcrab.clip plan NAME      offline: shows the request, cost and total so far
python -m tools.mudcrab.clip buy NAME       sends the two pictures and the prompt; costs money
python -m tools.mudcrab.clip sync NAME      collects the finished clip

Orders live in clips.json. A saved job file stops the same clip being bought twice.
"""

import json
import re
import shutil
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "gate-study"))
import street  # noqa: E402  The upload and request helpers, and the saved key

OUT = ROOT / "pipeline/mudcrab"
SPEND = OUT / "spend.jsonl"
RATE, CAP = 0.086, 10.0  # USD a second, silent 1080p, read 23 December 2026; the user's limit


def spent():
    rows = [json.loads(x) for x in SPEND.read_text(encoding="utf-8").splitlines()] if SPEND.exists() else []
    return sum(r.get("listed_usd", 0) for r in rows if r["service"] == "higgsfield")


def order(name):
    book = json.loads(Path(__file__).with_name("clips.json").read_text(encoding="utf-8"))
    clip = book["clips"][name]
    prompt = " ".join([clip["prompt"], book["look"], book["anatomy"]])
    args = dict(mode="pro", duration=clip["seconds"], sound="off", multi_shots=False, aspect_ratio="9:16", prompt=prompt)
    return clip, args, round(clip["seconds"] * RATE, 2)


def main(action, name):
    clip, args, cost = order(name)
    job, film = OUT / f"clip_{name}.json", OUT / f"clip_{name}.mp4"
    if action == "plan":
        print(json.dumps(args, indent=1), "\nframes", clip["first"], clip["last"], f"\ncost ${cost}, spent so far ${spent():.2f} of ${CAP:.0f}")
    elif action == "buy":
        if job.exists() or film.exists():
            raise SystemExit("Already ordered. Use sync.")
        if spent() + cost > CAP:
            raise SystemExit("Over the limit.")
        frames = {n: (OUT / n).read_bytes() for n in (clip["first"], clip["last"])}
        urls = {n: street.upload(d) for n, d in frames.items()}
        args["first_frame_url"], args["last_frame_url"] = urls[clip["first"]], urls[clip["last"]]
        with job.open("x") as f:
            json.dump({"state": "submission uncertain"}, f)
        rid = street.call(street.MODEL, args)["request_id"]
        job.write_text(json.dumps({"request_id": rid}))
        with SPEND.open("a", encoding="utf-8") as f:
            f.write(json.dumps(dict(at=datetime.now().isoformat(timespec="seconds"), service="higgsfield", what=f"clip {name}", job=rid, listed_usd=cost)) + "\n")
        print("Ordered", name, f"${cost}")
    elif action == "sync":
        rid = json.loads(job.read_text()).get("request_id", "")
        if not re.fullmatch("[a-zA-Z0-9_-]+", rid):
            raise SystemExit("Submission uncertain. Check the dashboard before any retry.")
        result = street.call(f"requests/{rid}/status")
        print(result["status"], str(result.get("error") or "")[:300])
        if result["status"] == "completed" and not film.exists():
            part = film.with_suffix(".part")
            with urllib.request.urlopen(street.media_url(result["video"]["url"]), timeout=90) as src, part.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            part.replace(film)
            print("Saved", film.name, film.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main(*sys.argv[1:3])
