"""Create an FCPXML timeline with three clean shots and independent audio stems."""
import argparse
import subprocess
import xml.etree.ElementTree as ET
import edit

def timeline(folder, variant=False):
    root = ET.Element("fcpxml",version="1.9")
    add = ET.SubElement
    res = add(root,"resources")
    add(res,"format",id="r1",name="FFVideoFormat720p24",frameDuration="1/24s",
        width="1280",height="720",colorSpace="1-1-1 (Rec. 709)")
    assets = [("r2","Gate-clean.mov"),("r3","Narration.wav"),("r4","Wind-and-score.wav")]
    for uid,filename in assets:
        attrs = dict(hasVideo="1",format="r1") if uid=="r2" else dict(
            hasAudio="1",audioSources="1",audioChannels="2",audioRate="44100")
        asset = add(res,"asset",id=uid,name=filename,start="0s",duration="30s",**attrs)
        add(asset,"media-rep",kind="original-media",src=(folder/filename).as_uri())
    project = add(root,"project",name="Whiterun - unloading trial" if variant else "Whiterun - outer gate")
    seq = add(project,"sequence",format="r1",duration="30s",tcStart="0s",tcFormat="NDF",audioLayout="stereo")
    spine = add(seq,"spine")
    t = 0
    for shot in edit.shots:
        clip = add(spine,"asset-clip",ref="r2",offset=f"{t}s",start=f"{t}s",
                   name=shot["name"],duration=str(shot["seconds"])+"s")
        if t==0:
            for i,role in enumerate(["dialogue","music"]):
                add(clip,"asset-clip",ref=f"r{i+3}",offset="0s",start="0s",lane=str(-1-i),
                    name=assets[i+1][1],duration="30s",audioRole=role)
        t += shot["seconds"]
    assert t==30
    ET.indent(root)
    (folder/"Whiterun.fcpxml").write_bytes(
        b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n'+ET.tostring(root,encoding="utf-8"))

def render(folder, variant=False):
    temp = folder/"rendering.mov"
    cmd = ["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s","1280x720","-r","24",
           "-i","-","-c:v","prores_ks","-profile:v","1","-threads","4","-pix_fmt","yuv422p10le",
           "-color_primaries","bt709","-color_trc","bt709","-colorspace","bt709","-vf","scale=out_color_matrix=bt709",str(temp)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as pipe:
        for i,img in enumerate(edit.source_frames(variant)):
            pipe.stdin.write(edit.grade(img,i,False).tobytes())
        pipe.stdin.close()
        if pipe.wait():
            raise SystemExit("Encoder failed")
    temp.replace(folder/"Gate-clean.mov")

if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--relink",action="store_true",help="Recreate only the timeline after moving the project")
    p.add_argument("--voices",type=edit.Path,default=edit.out)
    p.add_argument("--variant",action="store_true",help="Use street.mp4 and a separate Resolve-variant folder")
    p.add_argument("--pace",action="store_true",help="Use timing cues for the original George takes")
    args = p.parse_args()
    folder = edit.out/("Resolve-variant" if args.variant else "Resolve")
    folder.mkdir(exist_ok=True)
    if not args.relink:
        edit.soundtrack(args.voices,folder,pace=args.pace,variant=args.variant)
        render(folder,args.variant)
    timeline(folder,args.variant)
    print(folder/"Whiterun.fcpxml")
