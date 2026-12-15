"""Assemble the 30s working cut. Only local files are read."""
from pathlib import Path
import argparse
import json
import subprocess
import math

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.io import wavfile
from scipy import signal

root = Path(__file__).resolve().parent
out = root / "out"
shots = json.loads((root / "shots.json").read_text())
fps, w, h, sr = 24, 1280, 720, 44100
assert [s["seconds"] for s in shots] == [8,10,12], "Retime the titles and music before changing shot lengths."
cv2.setNumThreads(3)

def pace_take(v, shot_id):
    """Insert pauses at measured gaps in the December George takes, after leveling."""
    lead, pauses = {
        "01": (.55, [(2.96,.68)]),
        "02": (.60, [(3.58,.48)]),
        "03": (.32, [(1.15,1.18),(5.20,1.72)]),
    }[shot_id]
    for at, duration in reversed(pauses):
        i = round(at*sr)
        gap = v[i-800:i+800]
        if gap.size!=1600 or np.max(np.abs(gap))>.015:
            raise ValueError("Review pause positions for this recording before using --pace")
        v = np.concatenate((v[:i],np.zeros(round(duration*sr)),v[i:]))
    return np.pad(v,(round(lead*sr),0))

def unloading_sounds(bed):
    """Low, left-of-centre footsteps, canvas movement and a cart creak for shot 02."""
    rng = np.random.default_rng(321)
    def add(start, samples, pan=.60):
        i = round(start*sr)
        bed[i:i+len(samples)] += samples[:,None] * np.array([1.,pan])

    def rustle(start,length,band,level):
        t = np.arange(round(sr*length))/sr
        noise = signal.sosfilt(signal.butter(2,band,fs=sr,btype="bandpass",output="sos"),
                               rng.standard_normal(len(t)))
        add(start,noise*level*np.sin(np.pi*t/length)**2)

    for start in [9.35,9.71,9.97,10.14,10.37,10.60,10.90,11.17,11.45,11.76,
                  13.62,13.82,14.18,14.40,14.77,15.09,15.41,15.76,16.08]:
        t = np.arange(round(sr*.24))/sr
        volume = min(1,(start-9)/1.6,(16.5-start)/1.5)*rng.uniform(.7,1.1)
        add(start,.038*volume*np.sin(2*math.pi*(rng.uniform(95,137)*t-105*t*t))*
            np.exp(-24*t)*(1-np.exp(-450*t)))
        rustle(start-.02,.105,(370,3200),.018*volume)
    rustle(11.83,.48,(300,2400),.013)
    rustle(12.65,.92,(180,2000),.018)
    t = np.arange(round(sr*.62))/sr
    phase = 2*math.pi*(171*t+107*t*t+0.04*np.sin(t*94))
    add(12.91,.012*np.sin(np.pi*t/.62)**2*(np.sin(phase)+.5*np.sin(phase*3)))

def soundtrack(voice_dir=out, stem_dir=None, mix_path=out/"mix.wav", pace=False, variant=False):
    rng = np.random.default_rng(144)
    rng.random((490,4))  # Keep the original wind seed independent of snowfall generation.
    t = np.arange(sr*30)/sr
    bed = np.zeros((len(t),2))
    for ch in (0,1):
        breeze = signal.sosfilt(signal.butter(3,[85,740],btype="bandpass",fs=sr,output="sos"),
                                rng.standard_normal(len(t)))
        bed[:,ch] = breeze*(.018+.007*np.sin(t*2.1+ch)+.023*np.clip(t-18,0,1))
    for start,note,level in [(0,110,.045),(.74,164.81,.019),(2,220,.023),(4.8,246.94,.016),
                            (6.1,293.66,.015),(8,146.83,.035),(9,220,.018),(12.4,110,.037),
                            (14,164.81,.016),(16.6,220,.02),(18,98,.045),(18.4,146.83,.028),
                            (19.2,196,.018),(22,174.61,.017),(24,110,.045),(26,164.81,.019),
                            (28.1,220,.02)]:
        dt = np.maximum(0,t-start)
        env = (1-np.exp(-dt*10))*np.exp(-dt*.49)*level
        for ch in (0,1):
            phase = 2*math.pi*(note+ch*.14)*dt
            bed[:,ch] += env*(np.sin(phase)+.33*np.sin(phase*2)+.2*np.sin(phase*3))
    if variant:
        unloading_sounds(bed)
    voice_track = np.zeros_like(bed)
    for shot,start in zip(shots,[.63,8.14,18.55]):
        rate,v = wavfile.read(voice_dir/(shot["id"]+".wav"))
        v = v.astype(float)
        if v.ndim==2:
            v = v.mean(axis=1)
        v = signal.resample_poly(v,sr,rate)
        rms = np.sqrt(np.mean(v*v))
        if not np.isfinite(rms) or rms<=0:
            raise ValueError("Check voice recording for shot "+shot["id"])
        v *= .09 / rms
        if pace:
            v = pace_take(v,shot["id"])
        if len(v)>sr*({ "01":7.2, "02":9.7, "03":11.25 }[shot["id"]]):
            raise ValueError("Voice line too long for shot "+shot["id"])
        i = round(start*sr)
        voice_track[i:i+len(v)] += v[:,None]
    fade = np.clip(np.minimum(t/.32,(30-t)/.85),0,1)[:,None]
    if stem_dir:
        for name,track in [("Wind-and-score",bed),("Narration",voice_track)]:
            wavfile.write(stem_dir/(name+".wav"),sr,(np.tanh(track*fade*1.3)*31000).astype(np.int16))
        return
    wavfile.write(mix_path,sr,(np.tanh((bed+voice_track)*fade*1.3)*31000).astype(np.int16))

def title(kicker,title,sub):
    img = Image.new('RGBA',(w,h))
    d = ImageDraw.Draw(img)
    for y in range(294,h):
        d.line((0,y,w,y), fill=(7,16,21,int(217*((y-294)/(h-294))**1.33)))
    gold = '#fbd08a'
    fontdir = Path("C:/Windows/Fonts")
    def label(x,y,txt,font,size,color):
        d.text((x,y),txt,font=ImageFont.truetype(str(fontdir/font),size),fill=color,anchor="ls")
    d.polygon([(71,495),(77,501),(71,507),(65,501)],fill=gold)
    d.line((84,501,126,501),fill=gold,width=2)
    label(143,507,kicker,"segoeuib.ttf",17,gold)
    label(61,587,title,"georgia.ttf",75,"#fff8e9")
    label(67,633,sub,"georgiai.ttf",27,"#f6ede0")
    arr = np.asarray(img)
    return arr[:,:,2::-1].astype(np.float32), arr[:,:,3:4].astype(np.float32)/255

titles = [title("T A M R I E L    /    E X P A N D E D","Whiterun","How do you feed a city?"),
          title("W I N T E R    /    S E V E N    D A Y S","35 tonnes in reserve","If deliveries stop for a week")]

def estimate(local_shade=False):
    img = Image.new('RGBA',(w,h))
    d = ImageDraw.Draw(img)
    for y in range(380,h):
        d.line((0,y,w,y), fill=(7,16,21,int(221*((y-380)/(h-380))**1.1)))
    for y,txt,font,size,col in [
            (534,"W O R K I N G   A S S U M P T I O N S","segoeuib.ttf",16,"#fbd08a"),
            (600,"5 tonnes a day","georgia.ttf",58,"#fff8e9"),
            (644,"10,000 people  ×  0.5 kg of grain each","georgiai.ttf",25,"#f6ede0")]:
        d.text((1212,y),txt,font=ImageFont.truetype("C:/Windows/Fonts/"+font,size),fill=col,anchor="rs")
    arr = np.asarray(img)
    mask = arr[:,:,3:4].astype(np.float32)/255
    if local_shade:
        # Let the lift on the left read against the unshaded road.
        ramp = np.clip((np.arange(w)-330)/410,0,1)
        mask *= (ramp**2*(3-2*ramp))[None,:,None]
    return arr[:,:,2::-1].astype(np.float32), mask

titles.append(estimate())
street_title = estimate(local_shade=True)
y,x = np.mgrid[0:h,0:w]
vignette = (1-.205*((x/w-.5)**2+(y/h-.5)**2)*2).astype(np.float32)
shade = cv2.merge([vignette]*3)
snow = np.random.default_rng(144).random((490,4))
def grade(img,i,show_titles=True,variant=False):
    t = i/fps
    # Use the same framing and colour treatment for both versions of the second shot.
    f = cv2.addWeighted(img,1.17,img,0,-22,dtype=cv2.CV_32F)
    f *= shade
    if t>=18:
        dt = t-18
        flakes = np.zeros((h,w),np.uint8)
        for a,b,c,d in snow:
            xx = int((w*a-dt*(25+c*87)+12*math.sin(d*20+dt))%w)
            yy = int((h*b+dt*(42+c*115))%h)
            cv2.line(flakes,(xx,yy),(xx-int(c*3),yy+int(c*4)),int(70+d*100),1+int(c>.84),cv2.LINE_AA)
        alpha = cv2.GaussianBlur(flakes,(5,5),1.1).astype(np.float32)[:,:,None]/255
        f += (246-f)*alpha
    for lo,hi,(rgb,mask) in [(.42,6.3,titles[0]),(23.0,29.6,titles[1]),(8.6,16.65,street_title if variant else titles[2])]:
        if show_titles and lo<t<hi:
            f += (rgb-f)*(mask*min(1,(t-lo)/.65,(hi-t)/.55))
    f *= max(0,min(1,t/.43,(30-t)/.66))
    return np.clip(f,0,255).astype(np.uint8)

def source_frames(variant=False):
    """Share the same shot boundaries and camera timing across both exports."""
    street = None
    try:
        if variant:
            street = cv2.VideoCapture(str(out/"street.mp4"))
            if not street.isOpened():
                raise ValueError("Missing or unreadable street.mp4")
            rate = street.get(cv2.CAP_PROP_FPS)
            count = int(street.get(cv2.CAP_PROP_FRAME_COUNT))
            if not math.isfinite(rate) or rate<=0 or abs(count/rate-10)>.12:
                raise ValueError("Check street clip duration. Expected 10 seconds.")
            pos = -1
        for i in range(720):
            if street is not None and 192<=i<432:
                # Include both supplied endpoints even if the provider uses another frame rate.
                target = round((i-192)*(count-1)/239)
                while pos<target:
                    ok, frame = street.read()
                    if not ok:
                        raise ValueError("Missing frame in street clip")
                    pos += 1
                if abs(frame.shape[1]/frame.shape[0]-16/9)>.03:
                    raise ValueError("Expected a 16:9 street clip")
                im = cv2.resize(frame,(w,h))
            else:
                im = cv2.imread(str(out/"frames"/f"f_{i+1:04d}.png"))
            if im is None or im.shape!=(h,w,3):
                raise ValueError(f"Missing or wrong frame {i+1}")
            yield im
    finally:
        if street is not None:
            street.release()

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--variant",action="store_true",help="Use out/street.mp4 for shot 02")
    p.add_argument("--pace",action="store_true",help="Use timing cues for the original George takes")
    p.add_argument("--check",action="store_true",help="Make the mix and two layout proofs")
    p.add_argument("--voices",type=Path,default=out,help="Folder containing 01.wav, 02.wav, 03.wav")
    args = p.parse_args()
    mix = out/("mix-variant.wav" if args.variant else "mix.wav")
    soundtrack(args.voices,mix_path=mix,pace=args.pace,variant=args.variant)
    if args.check:
        for i,name in [(60,"frames/f_0061"),(320,"frames/f_0321"),(618,"frames/f_0619")]:
            frame = cv2.resize(cv2.imread(str(out/(name+".png"))),(w,h))
            cv2.imwrite(str(out/f"layout{i}.png"),grade(frame,i))
        return
    if not (out/"frames"/"f_0720.png").exists():
        raise SystemExit("Render the complete Blender sequence first.")
    dest = out/("Whiterun-variant.mp4" if args.variant else "Whiterun.mp4")
    cmd = ["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgr24","-s","1280x720",
           "-r","24","-i","-","-i",str(mix),"-c:v","libx264","-threads","4","-crf","16",
           "-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",str(dest)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        for i,im in enumerate(source_frames(args.variant)):
            encoder.stdin.write(grade(im,i,variant=args.variant).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise SystemExit("FFmpeg failed.")
    print(dest)

if __name__ == "__main__":
    main()
