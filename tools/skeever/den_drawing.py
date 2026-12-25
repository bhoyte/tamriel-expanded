"""Draw the foundation den: a cross-section and the camera's first view. Writes two SVG files.

Run: python tools/skeever/den_drawing.py
Section scale: 3 px = 1 cm.
"""
import math, random
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "pipeline/skeever/den_v3"
R = random.Random(7)
F = 'font-family="Segoe UI,Arial"'


def blob(cx, cy, rx, ry, rough=0.08, n=18):
    p = [(cx + rx * (1 + R.uniform(-rough, rough)) * math.cos(a), cy + ry * (1 + R.uniform(-rough, rough)) * math.sin(a)) for a in (2 * math.pi * k / n for k in range(n))]
    mid = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    s = mid(p[-1], p[0])
    d = f"M{s[0]:.1f},{s[1]:.1f}"
    for k in range(n):
        m = mid(p[k], p[(k + 1) % n])
        d += f"Q{p[k][0]:.1f},{p[k][1]:.1f} {m[0]:.1f},{m[1]:.1f}"
    return d + "Z"


def block(x, y, w, h):
    """A roughly squared foundation stone."""
    j = lambda: R.uniform(-6, 6)
    c = min(w, h) * 0.22
    p = [(x + c, y + j()), (x + w - c, y + j()), (x + w + j(), y + c), (x + w + j(), y + h - c), (x + w - c, y + h + j()), (x + c, y + h + j()), (x + j(), y + h - c), (x + j(), y + c)]
    return "M" + "L".join(f"{a:.1f},{b:.1f}" for a, b in p) + "Z"


def straw(n, box, cols, length=(12, 40), tilt=0.5, w=1.6):
    s = ""
    for _ in range(n):
        x, y = box(); a = R.gauss(0, tilt); q = R.uniform(*length) / 2
        s += f'<path d="M{x-q*math.cos(a):.1f},{y-q*math.sin(a):.1f}Q{x:.1f},{y+R.uniform(-6,6):.1f} {x+q*math.cos(a):.1f},{y+q*math.sin(a):.1f}" stroke="{R.choice(cols)}" stroke-width="{w*R.uniform(.6,1.3):.1f}" fill="none" stroke-linecap="round"/>'
    return s


def pup(x, y, s=1, flip=1, rot=0):
    return f'<g transform="translate({x},{y}) rotate({rot}) scale({s*flip},{s})"><path d="M-42,8Q-70,16 -80,4" stroke="#b98a7c" stroke-width="5" fill="none" stroke-linecap="round"/><path d="M-44,12Q-46,-20 -8,-20Q14,-20 24,-10Q40,-6 54,6Q50,14 30,13Q10,20 -20,18Q-40,18 -44,12Z" fill="#8a6a55"/><path d="M12,-12Q12,-26 22,-22Q24,-14 20,-8Z" fill="#b07f70"/><circle cx="53" cy="6" r="3.4" fill="#d9a093"/><path d="M31,-1q5,3 9,1" stroke="#3a2820" stroke-width="1.8" fill="none"/></g>'


STRAW = ["#d8bd7a", "#b99a58", "#8f7440", "#e6d197"]


def section():
    W, H = 1600, 1060
    soil = "".join(f'<path d="{blob(R.uniform(0,1600),R.uniform(230,1040),R.uniform(4,20),R.uniform(3,12),.2,9)}" fill="{R.choice(["#5d4a3b","#4a3a2f","#6d6257","#3f3128"])}" opacity=".7"/>' for _ in range(330))
    way = "M500,366L640,372C730,400 760,520 880,532C950,538 980,500 1050,480"
    room = blob(1180, 452, 184, 118, .035)
    wall = ""
    y = 40
    while y < 300:
        h = R.uniform(42, 60); h = min(h, 306 - y)
        wall += f'<path d="{block(520,y+2,122,h-4)}" fill="{R.choice(["#77797a","#686b6e","#84837f"])}" stroke="#2b2724" stroke-width="3"/>'
        y += h
    floor = "".join(f'<rect x="{x}" y="420" width="{w-5}" height="34" rx="6" fill="{c}"/>' for x, w, c in ((-10, 130, "#6d7275"), (120, 170, "#62676b"), (290, 140, "#73777a"), (430, 100, "#5f6468")))
    rock = "".join(f'<path d="{blob(x,y,a,b,.1,11)}" fill="{c}" stroke="#2b2724" stroke-width="3"/>' for x, y, a, b, c in ((1330, 120, 110, 95, "#5b5d5e"), (1560, 140, 90, 120, "#686a6a"), (760, 130, 130, 85, "#606263"), (1020, 95, 150, 80, "#54585a")))
    mother = '<g><path d="M1058,500Q1040,372 1168,362Q1300,356 1322,452Q1326,500 1290,528Q1306,470 1270,440Q1200,400 1130,440Q1098,462 1112,500Q1090,520 1058,500Z" fill="#8f918f"/><path d="M1070,430Q1100,372 1170,368Q1290,360 1314,440Q1270,392 1180,392Q1110,392 1070,430Z" fill="#c9cac5"/><path d="M1056,478Q1058,452 1092,450Q1118,452 1138,478Q1158,496 1184,508Q1180,520 1150,517Q1110,522 1080,514Q1056,504 1056,478Z" fill="#a5a6a2"/><path d="M1078,458Q1068,424 1088,416Q1106,430 1102,456Z" fill="#7a5a52" stroke="#a5a6a2" stroke-width="4"/><circle cx="1182" cy="512" r="6" fill="#d79b8e"/><path d="M1122,485q9,5 16,1" stroke="#2c211c" stroke-width="3" fill="none"/><path d="M1290,520Q1240,566 1160,560" stroke="#a88276" stroke-width="11" fill="none" stroke-linecap="round"/></g>'
    label = lambda x, y, t, u, x1, y1, x2, y2: f'<path d="M{x2},{y2}L{x1},{y1}" stroke="#f1e6cf" stroke-width="2" opacity=".8"/><circle cx="{x2}" cy="{y2}" r="5" fill="#f1e6cf"/><text x="{x}" y="{y}" {F} font-size="25" font-weight="700" fill="#fff">{t}</text>' + "".join(f'<text x="{x}" y="{y+27*(k+1)}" {F} font-size="20" fill="#dccfb6">{q}</text>' for k, q in enumerate(u))
    body = f'''<rect width="{W}" height="{H}" fill="#3a2d25"/>
<path d="M640,0H1600V205Q1400,190 1300,215T1000,205T640,212Z" fill="#1d2226"/>{soil}<rect width="640" height="420" fill="#26313b"/>{rock}
<path d="M1310,400C1400,370 1440,320 1452,205" stroke="#1a1310" stroke-width="96" fill="none"/>
<path d="M880,500C880,440 890,400 905,350" stroke="#1a1310" stroke-width="84" fill="none"/><path d="{blob(905,312,88,54,.06)}" fill="#1a1310"/>
<path d="{way}" stroke="#15100d" stroke-width="122" fill="none"/><path d="{room}" fill="#2a1c12"/><path d="{room}" fill="url(#warm)"/>
{floor}{wall}<path d="M508,304L650,290L652,326L512,346Z" fill="#8b8a85" stroke="#2b2724" stroke-width="3"/>
<path d="M330,421Q430,392 520,412L660,440L650,462L520,424Z" fill="#6b523f"/>{straw(26,lambda:(R.uniform(330,640),R.uniform(404,420)),STRAW,(14,34),.25)}
<rect x="90" y="222" width="150" height="198" rx="26" fill="#6a4a30" stroke="#2b1c12" stroke-width="4"/><path d="M90,262H240M90,380H240" stroke="#33363a" stroke-width="10"/><path d="M128,224V418M165,222V420M202,224V418" stroke="#3f2a1b" stroke-width="3"/>
<clipPath id="r"><path d="{room}"/></clipPath><g clip-path="url(#r)"><path d="M980,470Q1040,560 1180,556Q1320,560 1380,460V640H980Z" fill="#8f7440"/>{straw(420,lambda:(lambda x:(x,R.uniform(500+60*(1-((x-1180)/190)**2),585)))(R.uniform(1000,1360)),STRAW,(16,46),.5)}</g>
{mother}{pup(1212,532,.62)}{pup(1262,528,.6,-1)}{pup(1236,508,.6,1,-8)}{pup(1196,548,.6,-1,6)}{pup(1282,506,.56,-1,-14)}
<g clip-path="url(#r)">{straw(70,lambda:(R.uniform(1060,1320),R.uniform(548,580)),STRAW,(20,50),.4,2)}</g>
{pup(862,570,.66,-1,4)}
{"".join(f'<path d="{blob(R.uniform(850,960),R.uniform(330,350),R.uniform(7,13),R.uniform(6,10),.15,8)}" fill="{c}"/>' for c in ["#c08a45","#8d5a3b","#d5c7a3","#7a4a34","#c9a25a","#a9643e","#d5c7a3","#86703f"])}
<path d="{blob(1452,222,58,24,.15)}" fill="#6b523f"/>{straw(22,lambda:(R.uniform(1405,1500),R.uniform(205,232)),STRAW,(14,34),.5)}
<path d="M230,190C330,250 400,345 520,366" stroke="#8fc3e8" stroke-width="5" fill="none" stroke-dasharray="14 12" marker-end="url(#a)"/><path d="M600,372C700,396 730,492 830,520" stroke="#8fc3e8" stroke-width="5" fill="none" stroke-dasharray="14 12" marker-end="url(#a)"/>
<text x="40" y="52" {F} font-size="34" font-weight="700" fill="#fff">The den under the wall</text><text x="40" y="84" {F} font-size="21" fill="#dccfb6">Side view, drawn to scale</text>
<text x="260" y="150" {F} font-size="22" fill="#8fc3e8">Cold draught</text>
{label(300,530,"Way in: 36 cm",["Under a slipped foundation","stone, behind the barrels"],420,500,512,360)}
{label(640,700,"Low bend",["The lost pup ends up here,","where cold air settles"],720,670,850,592)}
{label(668,250,"Larder",["Hoarded grain,","roots, bones"],752,242,868,322)}
{label(1120,690,"Nest chamber: 120 cm",["A deep bowl of straw, sacking and fur,","raised above the bend"],1180,660,1180,575)}
{label(1140,262,"Bolt hole",["Loosely plugged","way out"],1260,258,1425,285)}
<path d="M1200,960H1500M1200,950V970M1500,950V970" stroke="#fff" stroke-width="3"/><text x="1350" y="1000" {F} font-size="22" fill="#fff" text-anchor="middle">1 metre</text>'''
    return W, H, body


def view():
    W, H = 900, 1600
    stones, y = "", 330
    while y < 1010:
        h = R.uniform(80, 120); x = R.uniform(-90, -10)
        while x < W:
            w = R.uniform(120, 230); g = R.randint(48, 74)
            stones += f'<path d="{block(x+4,y+4,w-8,h-8)}" fill="rgb({g},{g+5},{g+11})" stroke="#14171a" stroke-width="7" stroke-linejoin="round"/>'
            stones += "".join(f'<circle cx="{R.uniform(x+15,x+w-15):.0f}" cy="{R.uniform(y+12,y+h-12):.0f}" r="{R.uniform(1,5):.1f}" fill="#000" opacity=".25"/>' for _ in range(9))
            x += w
        y += h
    slabs = "".join(f'<path d="{d}" fill="{c}" stroke="#101417" stroke-width="7"/>' for d, c in (
        ("M-20,1078L250,1070L215,1175L-20,1190Z", "#46515b"), ("M262,1070L560,1074L590,1182L228,1176Z", "#3f4a54"), ("M572,1074L920,1066L920,1192L602,1182Z", "#4b565f"),
        ("M-20,1204L340,1190L300,1360L-20,1380Z", "#56626c"), ("M354,1190L760,1196L800,1372L314,1362Z", "#4d5963"), ("M774,1196L920,1206L920,1380L814,1372Z", "#59656f"),
        ("M-20,1396L180,1376L120,1620L-20,1620Z", "#5f6b75"), ("M196,1376L640,1386L670,1620L136,1620Z", "#64717b"), ("M656,1388L920,1396L920,1620L688,1620Z", "#586670")))
    fan = lambda: (lambda a, r: (455 + r * math.cos(a) * 1.35, 1052 + r * math.sin(a) * .62))(R.uniform(.05, 3.09), R.uniform(30, 235))
    crumbs = "".join((lambda p: f'<path d="{blob(p[0],p[1],R.uniform(3,14),R.uniform(3,9),.2,8)}" fill="{R.choice(["#5a4535","#6d5541","#463529","#7a6049"])}"/>')(fan()) for _ in range(240))
    barrel = lambda x, w, t: f'<g><path d="M{x},{t}Q{x-26},{(t+1090)/2} {x},1096H{x+w}Q{x+w+26},{(t+1090)/2} {x+w},{t}Z" fill="url(#wood)" stroke="#120c08" stroke-width="6"/>' + "".join(f'<path d="M{x+w*k},{t+4}Q{x+w*k+(k-.5)*46},{(t+1090)/2} {x+w*k},1092" stroke="#1c120b" stroke-width="4" fill="none"/>' for k in (.2, .4, .6, .8)) + "".join(f'<path d="M{x-14},{q}Q{x+w/2},{q+22} {x+w+14},{q}" stroke="#2b3036" stroke-width="24" fill="none"/>' for q in (t + 90, 980)) + "</g>"
    body = f'''<rect width="{W}" height="{H}" fill="#101418"/>{stones}
<rect y="0" width="{W}" height="1080" fill="url(#lamp)"/><rect width="{W}" height="420" fill="url(#top)"/>{slabs}
<path d="M352,1076Q338,952 398,914L540,900Q596,960 566,1076Z" fill="#050403"/><path d="M400,1076Q410,985 465,972Q520,985 522,1076Z" fill="#1b110a"/>
<path d="M330,930L352,866L600,838L618,902L560,914L396,936Z" fill="#59626a" stroke="#0f1214" stroke-width="6"/><path d="M356,872L598,845" stroke="#8a949c" stroke-width="4" opacity=".6"/>
<path d="M352,1070Q340,960 392,918" stroke="#0b0807" stroke-width="26" fill="none" opacity=".75" filter="url(#b)"/><path d="M400,936L560,916" stroke="#0b0807" stroke-width="20" opacity=".8" filter="url(#b)"/>
<path d="{blob(455,1092,238,62,.09,22)}" fill="#54402f"/><path d="M405,1062Q440,1110 420,1190L520,1192Q495,1110 520,1062Z" fill="#3f2f23" opacity=".85" filter="url(#b)"/>{crumbs}
{straw(75,lambda:(R.gauss(465,75),R.gauss(1092,42)),["#a89058","#8a7444","#c4ab70"],(18,60),.5,2)}{straw(16,lambda:(R.uniform(400,540),R.uniform(925,965)),["#8a7444","#6d5b36"],(24,60),1.3,2)}
<path d="M520,1030q26,26 14,60q-10,22 14,46" stroke="#8d8064" stroke-width="6" fill="none"/><path d="M500,1118l52,-12l18,26l-44,18z" fill="#7d7158" opacity=".9"/>
{barrel(-70,250,560)}{barrel(690,280,500)}<path d="M676,1006l12,8l-4,12l14,6l-8,14l12,8l-10,12l12,30h-26z" fill="#07090b"/><path d="M698,1016l16,-6M702,1032l20,-4M700,1050l18,2M704,1066l16,4" stroke="#9a7347" stroke-width="5" stroke-linecap="round"/>
<path d="M176,600Q230,700 340,860M176,600Q300,650 352,700M176,600Q190,760 214,840M206,700Q250,690 278,650M214,780Q280,760 318,690" stroke="#cdd6dc" stroke-width="2" fill="none" opacity=".2"/>
<rect y="1000" width="{W}" height="190" fill="url(#mist)"/><rect y="1240" width="{W}" height="360" fill="url(#near)"/>'''
    return W, H, body


DEFS = '''<defs><radialGradient id="warm" cx=".5" cy=".6"><stop offset="0" stop-color="#c9853f" stop-opacity=".55"/><stop offset="1" stop-color="#5a3417" stop-opacity=".2"/></radialGradient>
<radialGradient id="lamp" cx=".68" cy=".2" r=".75"><stop offset="0" stop-color="#ffb765" stop-opacity=".42"/><stop offset=".45" stop-color="#7a5a3c" stop-opacity=".1"/><stop offset="1" stop-color="#05080c" stop-opacity=".62"/></radialGradient>
<linearGradient id="top" x2="0" y2="1"><stop offset="0" stop-color="#07090c"/><stop offset="1" stop-color="#07090c" stop-opacity="0"/></linearGradient>
<linearGradient id="near" x2="0" y2="1"><stop offset="0" stop-color="#0a0f14" stop-opacity="0"/><stop offset="1" stop-color="#0a0f14" stop-opacity=".85"/></linearGradient>
<linearGradient id="mist" x2="0" y2="1"><stop offset="0" stop-color="#a9c3d6" stop-opacity="0"/><stop offset=".5" stop-color="#a9c3d6" stop-opacity=".16"/><stop offset="1" stop-color="#a9c3d6" stop-opacity="0"/></linearGradient>
<linearGradient id="wood"><stop offset="0" stop-color="#1f150e"/><stop offset=".5" stop-color="#5b412b"/><stop offset="1" stop-color="#1c130c"/></linearGradient>
<filter id="b" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="9"/></filter><marker id="a" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="4" markerHeight="4" orient="auto"><path d="M0,0L10,5L0,10Z" fill="#8fc3e8"/></marker></defs>'''

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (w, h, body) in (("den_section", section()), ("den_first_view", view())):
        (OUT / f"{name}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{DEFS}{body}</svg>', encoding="utf-8")
