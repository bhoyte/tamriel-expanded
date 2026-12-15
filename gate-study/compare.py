"""Offline shot 02 review. Use the same in/out points as the film."""
from pathlib import Path
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import edit

out = edit.out
width, height = 1920, 1200
panel = (928, 522)
positions = [(24, 90), (968, 90), (24, 654), (968, 654)]


def layout():
    img = Image.new("RGB", (width,height), "#101b20")
    draw = ImageDraw.Draw(img)
    fonts = Path("C:/Windows/Fonts")
    small = ImageFont.truetype(str(fonts/"segoeuib.ttf"), 19)
    serif = ImageFont.truetype(str(fonts/"georgia.ttf"), 34)
    draw.text((24,8), "Whiterun   /   The unloading yard", font=serif, fill="#fff6de")
    draw.text((1896,27), "SHOT  02     /     24 FPS", anchor="rm", font=small, fill="#f4c886")
    labels = ["01    BLENDER    /    ORIGINAL", "02    KLING O3    /    PORTERS",
              "03    BLENDER    /    REVISED GATE", "04    KLING O3    /    LIFT DETAIL   ×2"]
    for (x,y),label in zip(positions,labels):
        draw.text((x,y-23),label,anchor="lm",font=small,fill="#f4c886")
    return cv2.cvtColor(np.asarray(img),cv2.COLOR_RGB2BGR)


def review_frames():
    canvas = layout()
    # Only the street portion needs decoding. Close the generator at the cut.
    source = edit.source_frames(True)
    try:
        for _ in range(192):
            next(source)
        for i in range(240):
            name = f"f_{i+193:04d}.png"
            street = next(source)
            original = cv2.imread(str(out/"frames"/name))
            detail = cv2.imread(str(out/"detail"/"frames"/name))
            if original is None or detail is None:
                raise ValueError(f"Missing render for {name}")
            for (x,y),frame in zip(positions, (original,street,detail,street[360:720,:640])):
                canvas[y:y+panel[1],x:x+panel[0]] = cv2.resize(frame,panel,interpolation=cv2.INTER_AREA)
            canvas[14:49,1400:1650] = canvas[0,0]
            cv2.putText(canvas,f"00:{8+i//24:02d}:{i%24:02d}",(1480,38),
                        cv2.FONT_HERSHEY_SIMPLEX,.85,(236,245,255),2,cv2.LINE_AA)
            yield canvas
    finally:
        source.close()


if __name__ == "__main__":
    temp = out/"comparison.tmp.mp4"
    cmd = ["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{width}x{height}",
           "-r","24","-i","-","-ss","8","-t","10","-i",str(out/"mix-variant.wav"),
           "-c:v","libx264","-crf","16","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k",
           "-af","afade=t=in:d=0.1,afade=t=out:st=9.7:d=0.3","-movflags","+faststart",str(temp)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        for i,frame in enumerate(review_frames()):
            if i==120:
                cv2.imwrite(str(out/"comparison.jpg"),frame)
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise SystemExit("Review encode failed")
    temp.replace(out/"Whiterun-comparison.mp4")
