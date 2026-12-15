"""Local 3-second shot test and offline frame review. Run after check_reach."""
import json, subprocess, sys
from pathlib import Path
from PIL import Image

root=Path(__file__).resolve().parents[1]
art=root/'pipeline/set/art'
folder=art/'reach'
weather='--weather' in sys.argv
take='Weather02' if weather else 'Reach02'
shots=['PORTRAIT','RIBS','CITY','QUARTER','ASCENT','FRONT','CROWN','SE']
for i,cam in enumerate(shots):
    with Image.open(folder/(take+'-'+cam+'.png')) as im:
        assert im.size==((1080,1920) if i<5 else (1920,1080))
        im.verify()

# Keep each cut on a full frame. Only rendered art enters this proof.
frames=[32,20,38]
cut='Dragonsreach-Weather-3s.mp4' if weather else 'Dragonsreach-3s.mp4'
cmd=['ffmpeg','-loglevel','error','-y']
for cam in shots[:3]:
    cmd+=['-framerate','30','-i',take+'-'+cam+'.png']
chain=''.join(f'[{i}:v]loop=loop={n-1}:size=1:start=0,setpts=N/(30*TB)[s{i}];' for i,n in enumerate(frames))
cmd+=['-filter_complex',chain+'[s0][s1][s2]concat=n=3:v=1:a=0,fps=30,format=yuv420p[v]',
      '-map','[v]','-an','-c:v','libx264','-crf','15','-preset','medium','-movflags','+faststart',cut]
subprocess.run(cmd,cwd=folder,check=True)
stream=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',cut],cwd=folder))['streams'][0]
assert [stream['width'],stream['height'],int(stream['nb_frames']),float(stream['duration'])]==[1080,1920,90,3]
stats=json.loads((folder/(take+'-profiles.json')).read_text())
template=Path(__file__).with_name('reach_weather.html.in' if weather else 'reach_review.html.in').read_text(encoding='utf8')
page='Dragonsreach-Weather.html' if weather else 'Dragonsreach.html'
(folder/page).write_text(template.replace('@data@',json.dumps(stats)),encoding='utf8')
print('8 frames verified. 90-frame vertical cut and review ready.',stats)
