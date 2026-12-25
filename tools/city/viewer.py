"""Reuse the pan, zoom, split and keyboard shell of the first atlas."""

from survey import ROOT, OUT, read, Path, json

D = read(OUT / "city.json")
from ascent_profile import climb

D["climb"] = climb(D)
D["facts"] = [
    "The drawbridge points south before the turn to the main entrance.",
    "The gate ward lies between incoming pack traffic and the first fork in the high street.",
    "The Huntsman occupies the uphill side of the market road, close to the route into Wind.",
    "The farm remains southwest of town. The proposed house in the market district handles grain accounts.",
    "The gate road and high street meet at the market.",
    "The inn fronts the crescent behind the stalls. Follow the grain to trace a delivery from Pelagia.",
    "This post marks the change from market traffic to the high eastern terrace.",
    "The apothecary opens onto Inn Lane below the market. Its smaller frontage leaves room for neighbours.",
    "The proposed house sits south of the market toward the freight gate.",
    "Goods arrive below the market. The shop faces the lower residential streets.",
    "Olava’s house keeps to the southern edge of the Plains, away from the upper stair.",
    "The house east of Warmaiden’s sets the everyday scale for the surrounding rows.",
    "Smiths Court leaves the high street just inside the western gate. A channel runs past its western end.",
    "The public circuit keeps traffic off the roots.",
    "The temple, infirmary and baths share the high district. Their entrances face separate lanes.",
    "The house stands between the sacred circuit and the path to the eastern terrace.",
    "The shrine occupies the walk above the eastern edge of the sacred court.",
    "The north–south keel has a raised ridge. The entrance faces west toward the sacred tree.",
    "The exposed hearth sits on the high spur. The Underforge entrance is on a lower walk.",
    "The Gray-Mane house keeps its position on the approach to the sacred court.",
    "A short lane connects the upper residential rows to the Wind ascent.",
    "The temple road runs through the upper residential district.",
    "The house lies on the western edge of Wind. Steps interrupt the walk to the produce stalls.",
    "The clan hall sits north of the Gray-Mane house, near the gardens.",
    "The hall rests above the residential streets, against the northern wall.",
    "The great hall faces down the diagonal high bridge. The walk around the crown returns to the same landing.",
]
template = (ROOT / "tools/whiterun_atlas.html.in").read_text(encoding="utf-8-sig")


def between(a, b):
    return template[template.index(a) : template.index(b, template.index(a))]


html = template[: template.index("const layers=")]
html = html.replace("Whiterun · Tamriel Expanded", "Whiterun · The road to Dragonsreach").replace(
    "A city for 10,000 on the White River", "The road to Dragonsreach"
)
html = html.replace(
    between('<option value="water">', "</select>"),
    '<option value="anchor">Anchor shifts</option><option value="water">Water points</option><option value="cross">Crossings</option><option value="road">Cart routes</option><option value="grade">Foundations</option><option value="old">205 former sites</option>',
)
html = html.replace(
    "</style>",
    """#inspect button[data-trip],summary{color:var(--brass);font-size:12px;cursor:pointer}#inspect button[data-trip]{border:1px solid #edc88866;padding:6px}.trips{display:flex;gap:6px;flex-wrap:wrap;margin:10px 0}details p{font-family:Consolas,monospace}#query{width:110px;background:#0d1719;border:0;padding:5px 9px;border-right:1px solid var(--rule)}#query::placeholder{color:#b8c2bc}#inspect h3{font-size:17px;margin-top:10px}#inspect{width:min(318px,70%)}@media(max-width:1080px){#query{display:none}}@media(max-width:800px){#inspect{max-height:36%}}#key{max-width:78%;pointer-events:none}</style>""",
)
html = html.replace(
    '<button id="compare"',
    '<input placeholder="Name or ID ↵" id="query" aria-label="Find property by name or ID"><button id="compare"',
)
html = html.replace(
    "</nav>",
    '</nav><div id="fieldActions"><button id="ascent">Climb to Dragonsreach <span>↗</span></button><button id="archive">What happened to the 205 sites? →</button></div>',
).replace(
    "</style>", Path(__file__).with_name("fieldnotes.css").read_text(encoding="utf-8-sig") + "</style>"
)
html += Path(__file__).with_name("atlas.js").read_text(encoding="utf-8-sig")
html += (
    between("let layer=8", """$('places').innerHTML""")
    .replace(
        "n=>'whiterun-atlas/'",
        "n=>n===9?'whiterun-city/8.webp':n===10?'whiterun-atlas/8.webp':'whiterun-terrain/'",
    )
    .replace("ref=1", "ref=9")
)
html += """
opts.push('<option value="9">Previous · 1.15</option><option value="10">Illustration · 1.20</option>');
const baseName=n=>n===9?'Previous · 1.15 m/SU':n===10?'Illustration · 1.20 m/SU':layers[n-1][0];
places();
$('places').onchange=e=>e.target.value?house(sites[+e.target.value]):closeFocus();
$('query').onkeydown=e=>{
 e.stopPropagation();
 if(e.key==='Enter'){
 const q=e.target.value.toLowerCase().trim();
 const t=q&&sites.find(b=>(b.title+' '+(b.id||'')).toLowerCase().includes(q));
 if(t){house(t);e.target.value='';e.target.blur()}else e.target.setCustomValidity('No matching place or ID'),e.target.reportValidity()
 }
};
$('query').oninput=e=>e.target.setCustomValidity('');
"""
html += (
    between("function resetView", "const stops=")
    .replace("scale/1.2", "scale/data.scale")
    .replace("whiterun-atlas", "whiterun-terrain")
    .replace("layers[n-1][0]", "baseName(n)")
    .replace("layers[ref-1][0]", "baseName(ref)")
)
html += between("$('overlay').onchange", " let best=Math.max").replace(
    "layers[ref-1][0]", "baseName(ref)"
)
html += " selectAt(x,y)\n};\n" + between("for(let k of Object.keys(views))", "$('notes').onclick")
html += Path(__file__).with_name("fieldnotes.js").read_text(encoding="utf-8-sig")
html += "$('notes').onclick=ledger;resetView('city');change(8)\n</script></body></html>"
html = html.replace(
    "__ATLAS__", json.dumps(D, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
)
(OUT.parent / "Whiterun-Terrain.html").write_text(html, encoding="utf8")
