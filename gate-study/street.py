"""One paid street experiment, opt-in only. No automatic resubmission."""
import argparse
import hashlib
import json
from local_keys import get_key
from pathlib import Path
import re
import shutil
import struct
import urllib.error
import urllib.request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
API = "https://api.higgsfield.ai"
MODEL = "kling-video/o3/first-last-frame"


def plan():
    shot = json.loads((ROOT / "shots.json").read_text())[1]
    assert shot["id"] == "02" and shot["seconds"] == 10
    args = dict(mode="std", duration=10, sound="off", multi_shots=False,
                aspect_ratio="16:9", prompt=shot["prompt"])
    images = []
    for name in ["start.png","end.png"]:
        data = (OUT/name).read_bytes()
        if data[:8]!=b"\x89PNG\r\n\x1a\n" or struct.unpack(">II",data[16:24])!=(1920,1080):
            raise ValueError("Expected a 1920 x 1080 PNG for "+name)
        images.append(data)
    if images[0]==images[1]:
        raise ValueError("Identical keyframes")
    summary = {"model":MODEL, "arguments":args,
               "frame_hashes":[hashlib.sha256(i).hexdigest() for i in images]}
    code = hashlib.sha256(json.dumps(summary,sort_keys=True).encode()).hexdigest()[:16]
    return summary,code,images


def call(path,body=None):
    key = get_key("HF_KEY")
    if not key:
        raise SystemExit("Run Setup-API-Keys.cmd to save a Higgsfield key.")
    req = urllib.request.Request(API+"/"+path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization":"Key "+key,"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=60) as response:
        return json.load(response)


def media_url(url):
    if urlsplit(url).scheme!="https":
        raise ValueError("Expected HTTPS media")
    return url


def upload(data):
    meta = call("files/generate-upload-url",{"content_type":"image/png"})
    put = urllib.request.Request(media_url(meta["upload_url"]),data=data,
                                headers=meta["upload_headers"],method="PUT")
    with urllib.request.urlopen(put,timeout=90):
        return media_url(meta["public_url"])


def submit(code):
    summary,fingerprint,images = plan()
    if code!=fingerprint:
        raise SystemExit("Review both plates and the current plan before authorizing.")
    lock = OUT/"job.json"
    if lock.exists() or (OUT/"street.mp4").exists():
        raise SystemExit("Existing experiment. Check sync and the provider dashboard first.")
    args = summary["arguments"].copy()
    args["first_frame_url"],args["last_frame_url"] = map(upload,images)
    # If the request times out after billing, the lock survives and prevents a blind retry.
    with lock.open("x") as dest:
        json.dump({"plan":fingerprint,"state":"submission uncertain"},dest)
    response = call(MODEL,args)
    rid = response["request_id"]
    tmp = lock.with_suffix(".tmp")
    tmp.write_text(json.dumps({"plan":fingerprint,"request_id":rid}))
    tmp.replace(lock)
    print("Request saved. Use sync to check progress.")


def sync():
    rid = json.loads((OUT/"job.json").read_text()).get("request_id","")
    if not re.fullmatch("[a-zA-Z0-9_-]+",rid):
        raise SystemExit("Submission uncertain. Check the dashboard before any retry.")
    result = call(f"requests/{rid}/status")
    print("Status",result["status"])
    path = OUT/"street.mp4"
    if result["status"]=="completed" and not path.exists():
        tmp = path.with_suffix(".part")
        with urllib.request.urlopen(media_url(result["video"]["url"]),timeout=120) as src, tmp.open("wb") as dest:
            shutil.copyfileobj(src,dest)
        if tmp.stat().st_size==0:
            raise ValueError("Empty download")
        tmp.replace(path)
        print("Saved street.mp4")
    return result["status"]


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(required=True,dest="action")
    sub.add_parser("plan",help="Local only")
    sub.add_parser("submit").add_argument("--approve-paid",required=True,metavar="PLAN_CODE")
    sub.add_parser("sync")
    args = p.parse_args()
    if args.action=="plan":
        summary,code,_ = plan()
        print(json.dumps(summary,indent=2))
        print("Local only. Review start.png, end.png and current provider cost. Plan code",code)
    elif args.action=="submit":
        submit(args.approve_paid)
    else:
        sync()


if __name__=="__main__":
    try:
        main()
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"HTTP {exc.code}. Check the provider dashboard before retrying.") from None
    except (OSError,ValueError,KeyError):
        raise SystemExit("Check output files, connection and provider status before retrying.") from None
