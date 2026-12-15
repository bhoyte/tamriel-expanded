"""Desktop workflow for one paid comparison. Check mode performs no generation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import wave

import street
from local_keys import get_key

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
VOICE = OUT / "george"
EL = "https://api.elevenlabs.io/v1/"
SPEAKER = "JBFqnCBsd6RMkjVDRZzb"
MODEL = "eleven_multilingual_v2"
LINES = [
    "Imagine ten thousand people behind Whiterun's walls. How do you feed them?",
    "Ten carts a day, each carrying five hundred kilos. Unload outside the walls, and the gate stays clear.",
    "Now let it snow. A week without deliveries means thirty-five tonnes of grain in reserve. Where would you keep it?",
]
REPO = "https://github.com/bhoyte/tamriel-expanded.git"


def eleven(path, body=None):
    key = get_key("ELEVENLABS_API_KEY")
    if not key:
        raise RuntimeError("Missing ElevenLabs key")
    req = urllib.request.Request(EL+path, headers={"xi-api-key":key, "Content-Type":"application/json"},
                                 data=None if body is None else json.dumps(body).encode())
    with urllib.request.urlopen(req,timeout=90) as response:
        if body is None:
            return json.load(response)
        if not response.headers.get_content_type().startswith("audio/"):
            raise ValueError("Unexpected audio response")
        return response.read()


def check():
    OUT.mkdir(exist_ok=True)
    results = {}
    for name, probe in [
        ("Higgsfield", lambda: street.call("files/generate-upload-url", {"content_type":"image/png"})["upload_url"]),
        ("ElevenLabs", lambda: eleven("user/subscription")["character_limit"]),
    ]:
        try:
            probe()
            result = "OK"
        except urllib.error.HTTPError as e:
            result = f"HTTP {e.code} (check key permissions)"
        except (OSError, urllib.error.URLError, TimeoutError):
            result = "Connection failed"
        except (ValueError, KeyError, RuntimeError, SystemExit):
            result = "Check key or API response"
        results[name] = result
    try:
        git = subprocess.run(["git","-c","credential.interactive=false","ls-remote","--symref",REPO,"HEAD"],
                             env={**os.environ,"GIT_TERMINAL_PROMPT":"0"},capture_output=True,timeout=30)
        results["GitHub"] = "OK" if not git.returncode else "Check connection and repo access"
    except (OSError, subprocess.TimeoutExpired):
        results["GitHub"] = "Git unavailable or timed out"
    for name, status in results.items():
        print(name, status, flush=True)
    (OUT/"connections.json").write_text(json.dumps(results,indent=2))
    return results


def voice_line(index):
    VOICE.mkdir(exist_ok=True, parents=True)
    line = LINES[index]
    audio = VOICE / f"{index+1:02d}.mp3"
    wav = audio.with_suffix(".wav")
    lock = audio.with_suffix(".request")
    spec = {"text":line,"model_id":MODEL}
    fingerprint = hashlib.sha256((SPEAKER+json.dumps(spec)).encode()).hexdigest()
    if lock.exists():
        if lock.read_text()!=fingerprint or not audio.exists():
            raise SystemExit("Voice request changed or uncertain. Review the provider history before retrying.")
    else:
        if audio.exists() or wav.exists():
            raise SystemExit("Existing recording without matching request. Preserve it before continuing.")
        with lock.open("x") as f:
            f.write(fingerprint)
        data = eleven(f"text-to-speech/{SPEAKER}?output_format=mp3_44100_128",spec)
        part = audio.with_suffix(".part")
        part.write_bytes(data)
        part.replace(audio)
    if not wav.exists():
        seconds = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration",
                        "-of","csv=p=0",str(audio)]))
        speed = max(1, seconds/[7.0,9.5,11.0][index])
        if speed>1.2:
            raise SystemExit("Narration too long. Original MP3 kept for editing.")
        temp = audio.with_suffix(".tmp.wav")
        subprocess.run(["ffmpeg","-v","error","-y","-i",str(audio),"-af",f"atempo={speed}",
                        "-ar","44100","-ac","1",str(temp)],check=True)
        with wave.open(str(temp),"rb") as f:
            if not 0 < f.getnframes()/f.getframerate() <= [7.2,9.7,11.25][index]:
                raise SystemExit("Review narration timing.")
        temp.replace(wav)
    print("Ready",wav.name,flush=True)


def ready_video():
    result = street.sync()
    if result in {"failed","nsfw","canceled","cancelled"}:
        raise SystemExit("Video job ended without a clip. Review the provider dashboard.")
    return (OUT/"street.mp4").exists()


def live(results):
    if not all(shutil.which(x) for x in ("ffprobe","ffmpeg")) or not (OUT/"frames/f_0720.png").exists():
        raise SystemExit("Finish the local render and install FFmpeg first.")
    summary,code,_ = street.plan()
    if results["Higgsfield"]!="OK":
        raise SystemExit("Check Higgsfield connectivity first.")
    if results["ElevenLabs"]!="OK":
        if "HTTP 401" not in results["ElevenLabs"] and "HTTP 403" not in results["ElevenLabs"]:
            raise SystemExit("Check ElevenLabs connectivity first.")
        print("Subscription read unavailable. A restricted TTS key may still work.")
    if not (OUT/"job.json").exists() and not (OUT/"street.mp4").exists():
        print(summary["arguments"]["prompt"])
        print("Review out/start.png and out/end.png. Upload both and request one 10 s standard clip?")
        print("List estimate USD 0.683. Confirm current rates before proceeding.")
        if input("Type VIDEO to submit, or Enter to exit: ").strip()!="VIDEO":
            return
        street.submit(code)
    elif (OUT/"job.json").exists() and json.loads((OUT/"job.json").read_text()).get("plan")!=code:
        raise SystemExit("The saved job belongs to a different plan.")
    video = (OUT/"street.mp4").exists() or ready_video()
    if not all((VOICE/f"{i:02d}.wav").exists() for i in (1,2,3)):
        print(*LINES,sep="\n")
        print("George, Multilingual v2. Up to 3 requests,",sum(map(len,LINES)),"characters total.")
        if input("Type VOICE to generate narration, or Enter to keep scratch audio: ").strip()=="VOICE":
            for index in range(3):
                voice_line(index)
    for _ in range(60):
        if video:
            break
        time.sleep(10)
        video = ready_video()
    if not video:
        raise SystemExit("Job pending. Run again to resume without another video submission.")
    args = [sys.executable,str(ROOT/"edit.py"),"--variant"]
    if all((VOICE/f"{i:02d}.wav").exists() for i in (1,2,3)):
        args += ["--voices",str(VOICE)]
    subprocess.run(args,check=True)
    print("Ready for review in out/Whiterun-variant.mp4")


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live",action="store_true")
    args = parser.parse_args()
    try:
        status = check()
        if args.live:
            live(status)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"HTTP {e.code}. Check provider history. Do not delete request files.") from None
    except (OSError,ValueError,KeyError,RuntimeError,subprocess.CalledProcessError):
        raise SystemExit("Check connection, provider history and media. No automatic retry.") from None
