"""Read-only timeline and media checks for the Resolve handoff."""
from pathlib import Path
import argparse
import json
import subprocess
import xml.etree.ElementTree as ET
from fractions import Fraction

parser = argparse.ArgumentParser()
parser.add_argument("--variant",action="store_true")
args = parser.parse_args()
folder = Path(__file__).resolve().parent/"out"/("Resolve-variant" if args.variant else "Resolve")
xml = ET.parse(folder/"Whiterun.fcpxml")
clips = xml.findall(".//spine/asset-clip")
assert [(c.get("offset"), c.get("duration")) for c in clips]==[("0s","8s"),("8s","10s"),("18s","12s")]
assert len(xml.findall(".//spine/asset-clip/asset-clip"))==2
assert xml.find(".//format").get("frameDuration")=="1/24s"
assert xml.find(".//sequence").get("duration")=="30s"
assets = xml.findall(".//resources/asset")
assert len(assets)==3
assert {c.get("ref") for c in xml.findall(".//asset-clip")}=={a.get("id") for a in assets}
for asset in assets:
    path = folder/asset.get("name")
    assert path.as_uri()==asset.find("media-rep").get("src")
    streams = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams",
                         "-of","json",str(path)]))["streams"]
    assert len(streams)==1
    s=streams[0]
    assert float(s["duration"])==30
    if s["codec_type"]=="video":
        assert s["codec_name"]=="prores" and int(s["nb_frames"])==720
        assert Fraction(s["avg_frame_rate"])==24
        assert (s["width"],s["height"])==(1280,720)
    else:
        assert s["codec_name"]=="pcm_s16le" and int(s["sample_rate"])==44100 and s["channels"]==2
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(path),"-f","null","-"],check=True)
    print(path.name, "verified")
print("30 s, three cuts, two audio stems, all media present.")
