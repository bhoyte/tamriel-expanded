"""First occupation. Screen connected geometry and operations on extracted ground."""
import heapq
import json
import math
import sys
from copy import deepcopy

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter1d
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

from engine import cliffs, options as op, hydrology as hy, calibrate as cal, freight as f, food, woodland, livelihood as live

def walk(free,z,starts,targets,grade):
    graph=hy.street_graph(free).tocoo()
    ok=abs(z.ravel()[graph.row]-z.ravel()[graph.col])<=grade/100*graph.data+1e-7
    graph.data[~ok]=np.inf
    ids=np.flatnonzero(free&starts)
    if not len(ids) or not np.any(free&targets):return None
    dist,prev,_=dijkstra(graph.tocsr(),directed=False,indices=ids,min_only=True,return_predecessors=True)
    goal=int(np.argmin(np.where((targets&free).ravel(),dist,np.inf)))
    if not np.isfinite(dist[goal]):return None
    nodes=[goal]
    while prev[nodes[-1]]>=0:nodes.append(prev[nodes[-1]])
    nodes=np.array(nodes[::-1])
    line=np.array(np.unravel_index(nodes,z.shape))[::-1].T
    return dict(length_m=float(dist[goal]),path=line.tolist(),low_m=float(z.ravel()[nodes].min()))

def village(s):
    case=s.spec
    plan={}
    
    layout=cal.screen(case,s.refs,s.cells,s.raw,s.meta,s.meta["linear_scale_multiplier"],s.units,True,plan)
    hull,available,street,protected=plan['masks']
    basis=np.asarray(layout['basis'])
    low=np.asarray(layout['local_grid_origin_m'])
    origin=np.asarray(layout['pivot_gu'])
    def world(p):return (p+low)@basis.T/s.factor+origin
    def local(p):return (p-origin)@basis*s.factor-low
    s.plot["village_world"]=world
    y,x=np.indices(hull.shape)
    gu=world(np.stack([x,y],axis=2))
    z=s.ground(gu)
    
    
    c=case['fieldwork']['homes']
    blocked=np.zeros_like(hull)
    objects=[]
    for r in s.refs.values():
     if r["disabled"] or r["enable_parent"] or not r["name"].startswith(tuple(c["protect"])): continue
     pt=local(np.array(r['game_xyz'][:2]))
     if not(-15<pt[0]<hull.shape[1]+15 and -15<pt[1]<hull.shape[0]+15):continue
     if r.get("bounds_gu"):
      lo,hi=np.array(r["bounds_gu"]).reshape(2,3)[:,:2]*r["scale"]/s.units
      a=r["rot_rad"][2]
      rot=np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])
      q=(np.stack([x,y],axis=2)-pt)@basis.T@rot
      mask=f.norm(q-np.clip(q,lo,hi))<=c["feature_buffer_m"]
     else:mask=np.hypot(x-pt[0],y-pt[1])<=c["feature_buffer_m"]
     blocked|=mask
     objects.append((r["name"],mask))
    dist=distance_transform_edt(~street)
    avail=available&~blocked&(z>c["flood_screen_m"])
    sites=cal.pack(avail,z,dist,s.cal)
    
    rejected=[]
    for a,b,w,h,*_ in layout["sites"][:len(c["candidates"])]:
        rejected.append(dict(xy=[a,b],conflicts=[k for k,m in objects if m[b:b+h+1,a:a+w+1].any()]))
    chosen=[]
    for point in c["candidates"]:
        ref,=[site for site in sites if site[:2]==point]
        chosen.append(ref)
    if len(chosen)+len(s.cal["premises"])!=case["enlargement"]["target_households"]:
        raise ValueError("Housing count changed")
    pads=[]
    for a,b,w,h,*_ in chosen:
        pw,ph=sorted(s.cal["cottage_pad_m"],reverse=w>h)
        pads.append((abs(x-a-w/2)<=pw/2)&(abs(y-b-h/2)<=ph/2))
    free=hull&~protected&~blocked&~np.logical_or.reduce(pads)&(z>=s.cal["min_height_over_water_m"])
    # Keep a one-metre shoulder around a two-metre route centre, including corners.
    free=distance_transform_edt(np.pad(free,1))[1:-1,1:-1]>c["path_width_m"]/2
    out=hy.distribution(s,trial_sites=chosen,exclusions=blocked)
    taps=np.rint(local(s.plot["taps"])).astype(int)
    houses=[]
    roles=[k for k,n in case["enlargement"]["new_home_roles"].items() for _ in range(n)]
    for i,(t,mask,role) in enumerate(zip(chosen,pads,roles,strict=True)):
        a,b,w,h,*_=t
        doors=(distance_transform_edt(~mask)==2)&(abs(x-a-w/2)<w/2)&(abs(y-b-h/2)<h/2)
        street_link=walk(free,z,doors,street,c["max_path_pct"])
        tap=taps[out["collection"]["assigned"][i+len(s.cal["premises"])]]
        tap_link=None
        if street_link:
            dx,dy=street_link["path"][0]
            tap_link=walk(free,z,(x==dx)&(y==dy),np.hypot(x-tap[0],y-tap[1])<=2,c["max_path_pct"])
        floor=max(float(z[mask].max()),c["flood_screen_m"]+c["floor_freeboard_m"])
        houses.append(dict(role=role,plot=t[:4],centre_m=(world(np.array([a+w/2,b+h/2]))*s.factor).tolist(),
            relief_m=t[4],floor_min_m=floor,ground_min_m=float(z[mask].min()),street=street_link,tap=tap.tolist(),tap_path=tap_link))
    s.plot["settlement"]=(z,hull,street,protected,blocked,pads,taps,local)
    trips=np.array(out["walks_m"])
    for i,home in enumerate(houses):
        if home["tap_path"]:
            trips[len(s.cal["premises"])+i]=home["tap_path"]["length_m"]+4
    assigned=np.array(out["collection"]["assigned"])
    checked=hy.collection(s,trips,assigned,s.plot["sites"])
    return dict(previous=rejected,houses=houses,walks=out["walks_m"],feeds=out["feeds"],door_trial=checked["busy"]["ice"]["rate_minutes"],
        ice=out["collection"]["busy"]["ice"]["shared"],first_rate=out["collection"]["busy"]["ice"]["first_passing_rate_lps"])


def storm(area,c):
    return [float(area*c["coefficient"]*rain/3600) for rain in c["rain_mm_h"]]


def spill_surface(z, water, lift=1e-4):
    """Fill closed hollows to their spill level, with a tiny slope toward the way out.

    Storage in the hollows is ignored, so catchments err on the wet side.
    """
    level = z.astype(float).copy()
    seen = water.copy()
    seen[[0, -1]] = True
    seen[:, [0, -1]] = True
    queue = [(level[i, j], i, j) for i, j in np.argwhere(seen).tolist()]
    heapq.heapify(queue)
    rows, cols = z.shape
    while queue:
        h, i, j = heapq.heappop(queue)
        for u in range(max(0, i - 1), min(rows, i + 2)):
            for v in range(max(0, j - 1), min(cols, j + 2)):
                if not seen[u, v]:
                    seen[u, v] = True
                    level[u, v] = max(level[u, v], h + lift)
                    heapq.heappush(queue, (level[u, v], u, v))
    return level


def intercept(z,hit,step,water):
    """Follow steepest native descent to the first trail cell. Flats and sinks stop."""
    acc=np.ones(z.shape,dtype=np.int64)
    ii=np.arange(z.size).reshape(z.shape)
    to=ii.copy()
    slope=np.zeros_like(z)
    outside=np.zeros_like(z,dtype=bool)
    outside[[0,-1]]=True
    outside[:,[0,-1]]=True
    for u in [-1,0,1]:
        for v in [-1,0,1]:
            if u==v==0:continue
            q=(z-np.roll(z,(u,v),axis=(0,1)))/math.hypot(u,v)
            q[:u if u>0 else 0]=-np.inf
            q[:,:v if v>0 else 0]=-np.inf
            if u<0:q[u:]=-np.inf
            if v<0:q[:,v:]=-np.inf
            use=(q>slope)&~hit&~water
            to[use]=np.roll(ii,(u,v),axis=(0,1))[use]
            slope[use]=q[use]
    src=np.flatnonzero(to!=ii)
    for i in src[np.argsort(z.flat[src])[::-1]]:
        j=to.flat[i]
        acc.flat[j]+=acc.flat[i]
        outside.flat[j]|=outside.flat[i]
    return acc[hit]*step**2,outside[hit]


def runoff(s,c):
    o,z,step,_,_,wet,_=s.plot["haul_surface"]
    D,xy,*_=s.plot["pack_trace"]
    x=o[0]+np.arange(z.shape[1])*step
    y=o[1]-np.arange(z.shape[0])*step
    col=np.flatnonzero((x>=xy[:,0].min()-300)&(x<=xy[:,0].max()+300))
    row=np.flatnonzero((y>=xy[:,1].min()-300)&(y<=xy[:,1].max()+300))
    window=np.ix_(row,col)
    s.plot["spill"]=spill_surface(z,wet<=0)
    pts=np.stack(np.meshgrid(x[col],y[row]),axis=2)
    dist,ix=cKDTree(xy).query(pts)
    hit=dist<=step/np.sqrt(2)
    area,boundary=intercept(s.plot["spill"][window],hit,step,wet[window]==0)
    bins=(D[ix[hit]]/c["reach_m"]).astype(int)
    total=np.bincount(bins,weights=area)
    cap=1000*c["drain_width_m"]*c["flow_depth_m"]*c["velocity_m_s"]*(1-c["blockage"])
    segments=[dict(start_m=int(i*c["reach_m"]),area_m2=float(a),peak_lps=storm(a,c),truncated=bool(boundary[bins==i].any())) for i,a in enumerate(total)]
    profile=s.plot["tread"][0]
    side=s.plot["pack_trace"][4][:,-1]-xy
    side/=f.norm(side)[:,None]
    for seg in segments:
        section=(D>=seg["start_m"])&(D<seg["start_m"]+c["reach_m"])
        alternatives=[]
        for sign in (-1,1):
            ends=xy[section]+sign*side[section]*c["outlet_reach_m"]
            fall=c["invert_depth_m"]+c["outlet_reach_m"]*c["outlet_grade_pct"]/100
            margin=profile[section]-fall-f.sample(z,o,step,ends)[0]
            alternatives.append(float(margin.max()))
        seg["best_daylight_m"]=max(alternatives)
    wide=cap*c["relief_width_m"]/c["drain_width_m"]
    return dict(cap_lps=cap,segments=segments,worst=max(segments,key=lambda r:r["area_m2"]),
        no_outlet=sum(seg["best_daylight_m"]<=0 for seg in segments),wide_cap_lps=wide,
        overloads=[sum(seg["peak_lps"][k]>cap for seg in segments) for k in range(len(c["rain_mm_h"]))])


def descend(z, start, stop):
    """Follow the steepest native descent from one grid cell. Return the last cell and why it ended."""
    i, j = start
    for _ in range(z.size):
        if stop[i, j]:
            return (i, j), "hit"
        if i in (0, z.shape[0] - 1) or j in (0, z.shape[1] - 1):
            return (i, j), "edge"
        near = z[i - 1 : i + 2, j - 1 : j + 2]
        fall = (z[i, j] - near) / np.array(
            [[2**0.5, 1, 2**0.5], [1, np.inf, 1], [2**0.5, 1, 2**0.5]]
        )
        k = int(fall.argmax())
        if fall.flat[k] <= 0:
            return (i, j), "hollow"
        i, j = i + k // 3 - 1, j + k % 3 - 1
    raise ValueError("Descent did not end")


def accumulate(own, target):
    """Add each section's flow to the section it feeds. A loop means the drains cannot work."""
    total = np.array(own, float)
    waiting = np.bincount([t for t in target if t is not None], minlength=len(own))
    ready = [i for i in range(len(own)) if not waiting[i]]
    done = 0
    while ready:
        i = ready.pop()
        done += 1
        j = target[i]
        if j is not None:
            total[j] += total[i]
            waiting[j] -= 1
            if not waiting[j]:
                ready.append(j)
    if done != len(own):
        raise ValueError("Drain sections feed each other")
    return total


def drain_network(s, c, drains):
    """Find an outlet or a downhill neighbour for every section, then add up shared flow."""
    origin, z, step, obstacle, _, wet, _ = s.plot["haul_surface"]
    D, xy, *_ = s.plot["pack_trace"]
    profile = s.plot["tread"][0]
    side = s.plot["pack_trace"][4][:, -1] - xy
    side /= f.norm(side)[:, None]
    n = len(drains["segments"])
    section = np.minimum((D / c["reach_m"]).astype(int), n - 1)
    tree = cKDTree(xy)
    cells = np.stack(
        np.meshgrid(
            origin[0] + np.arange(z.shape[1]) * step,
            origin[1] - np.arange(z.shape[0]) * step,
        ),
        axis=2,
    )
    gap, near = tree.query(cells)
    trail_cells = gap <= step / 2**0.5
    stop = trail_cells | (wet <= 0)
    half = s.spec["access_options"]["routes"]["pack"]["width_m"] / 2
    level = np.array([profile[section == i].mean() for i in range(n)])

    def outlet(i, longest, setback):
        """Shortest drain from section i to open ground, or None."""
        reach = np.arange(1, longest + 1.0)
        fall = c["invert_depth_m"] + reach * c["outlet_grade_pct"] / 100
        best = None
        for k in np.flatnonzero(section == i):
            for sign in (-1, 1):
                line = xy[k] + sign * side[k] * (half + reach)[:, None]
                bed = profile[k] - fall
                ground = f.sample(z, origin, step, line)[0]
                open_air = np.flatnonzero(bed > ground)
                if not len(open_air):
                    continue
                m = open_air[0]
                trench = float(max(0, (ground[: m + 1] - bed[: m + 1]).max()))
                if trench > c["max_trench_m"]:
                    continue
                if best is not None and (reach[m], trench) >= best[:2]:
                    continue
                # An outlet may not cross another part of the trail or a protected area.
                other = tree.query_ball_point(line[: m + 1], half + c["outlet_clear_m"])
                if any(np.any(abs(D[o] - D[k]) > c["reach_m"]) for o in other if o):
                    continue
                if setback and f.sample(obstacle, origin, step, line[m : m + 1])[0][0] < 0:
                    continue
                cell = tuple(
                    np.rint([(origin[1] - line[m][1]) / step, (line[m][0] - origin[0]) / step]).astype(int)
                )
                last, why = descend(s.plot["spill"], cell, stop & ~(trail_cells & (section[near] == i)))
                to = None
                if why == "hit" and trail_cells[last]:
                    to, why = int(section[near[last]]), "trail"
                    # Water returned to an equal or higher leg would pool or circle.
                    if level[to] >= level[i]:
                        continue
                elif why == "hit":
                    why = "river"
                uphill = f.sample(z, origin, step, (xy[k] - sign * side[k] * 3)[None])[0][0]
                best = (reach[m], trench, k, bool(uphill > profile[k]), line[m], to, why)
        return best

    rows = []
    for i in range(n):
        row = dict(start_m=float(i * c["reach_m"]), area_m2=drains["segments"][i]["area_m2"], bank_drain=False)
        best = outlet(i, c["max_outlet_m"], True)
        if best is None:
            # The drain runs on to a lower neighbour. At a low point it needs its own route to the river bank.
            lower = [q for q in (i - 1, i + 1) if 0 <= q < n]
            q = lower[int(np.argmin(level[lower]))]
            if level[q] < level[i]:
                rows.append({**row, "outlet": None, "to": q, "ends": "carried"})
                continue
            best = outlet(i, c["bank_outlet_m"], False)
            row["bank_drain"] = best is not None
        if best is None:
            rows.append({**row, "outlet": None, "to": None, "ends": "trapped"})
            continue
        distance, trench, k, culvert, end, to, why = best
        row.update(
            outlet=dict(at_m=float(D[k]), length_m=float(distance), trench_m=trench, crosses_tread=culvert, start_m=xy[k].tolist(), end_m=end.tolist()),
            to=to,
            ends=why,
        )
        rows.append(row)
    target = [r["to"] for r in rows]
    peaks = [accumulate([storm(r["area_m2"], c)[k] for r in rows], target) for k in range(len(c["rain_mm_h"]))]
    # Manning flow on each section's own gradient, with half the depth lost to debris.
    area = c["drain_width_m"] * c["flow_depth_m"]
    radius = area / (c["drain_width_m"] + 2 * c["flow_depth_m"])
    for i, r in enumerate(rows):
        use = np.flatnonzero(section == i)
        grade = max(abs(profile[use[-1]] - profile[use[0]]) / max(D[use[-1]] - D[use[0]], 1e-9), c["min_drain_grade_pct"] / 100)
        speed = radius ** (2 / 3) * grade**0.5 / c["manning_n"]
        r.update(
            total_lps=[float(q[i]) for q in peaks],
            grade_pct=float(grade * 100),
            full_speed_m_s=float(speed),
            local_cap_lps=float(1000 * area * speed * (1 - c["blockage"])),
        )
        r["lined_width_m"] = float(c["drain_width_m"] * max(1, r["total_lps"][-1] / r["local_cap_lps"]))
        r["width_needed_m"] = float(c["drain_width_m"] * max(1, r["total_lps"][-1] / min(r["local_cap_lps"], drains["cap_lps"])))
    placed = [r["outlet"] for r in rows if r["outlet"]]
    return dict(
        sections=rows,
        outlets=len(placed),
        carried=sum(r["ends"] == "carried" for r in rows),
        trapped=sum(r["ends"] == "trapped" for r in rows),
        hollows=sum(r["ends"] == "hollow" for r in rows),
        returned_to_trail=sum(r["ends"] == "trail" for r in rows),
        tread_crossings=sum(o["crosses_tread"] for o in placed),
        longest_outlet_m=max(r["outlet"]["length_m"] for r in rows if r["outlet"] and not r["bank_drain"]) if len(placed) > sum(r["bank_drain"] for r in rows) else 0.0,
        bank_drains=[r["outlet"] for r in rows if r["bank_drain"]],
        deepest_trench_m=max((o["trench_m"] for o in placed), default=0.0),
        peak_lps=[float(q.max()) for q in peaks],
        overloads=[int(sum(q > drains["cap_lps"])) for q in peaks],
        wide_overloads=[int(sum(q > drains["wide_cap_lps"])) for q in peaks],
        lined_overloads=[sum(r["total_lps"][k] > r["local_cap_lps"] for r in rows) for k in range(len(peaks))],
        widest_lined_m=max(r["lined_width_m"] for r in rows),
        widest_needed_m=max(r["width_needed_m"] for r in rows),
        fast_sections=sum(r["full_speed_m_s"] > c["earth_speed_m_s"] for r in rows),
    )


def trail(s,c):
    spec=s.spec
    opt=spec["access_options"]
    D,xy,H,earth,strip,radius=s.plot["pack_trace"]
    o,z,step,*_=s.plot["haul_surface"]
    cfg={**spec["northern_freight"],**opt["routes"]["pack"]}
    d,_,_,h=s.plot["approaches"]["far"]
    tie=(h[-1]-h[-2])/(d[-1]-d[-2]),0
    width=cfg["width_m"]
    span=np.linspace(-width/2,width/2,strip.shape[1])
    natural=(earth[:,-1]-earth[:,0])/width
    slope=gaussian_filter1d(np.sign(natural),c["transition_m"]/cfg["station_m"])*c["trail_cross_pct"]/100
    slope*=np.minimum(1,np.minimum(D,D[-1]-D)/c["transition_m"])
    cross=slope[:,None]*span
    step_edges=f.norm(np.diff(strip,axis=0))
    tier=spec["enlargement"]["human_scale_caps_m"]["retaining_wall_tier_max_m"]
    variants={}
    for n in c["string_sizes"]:
        length=c["pitch_m"]*n
        profile,stops,_=f.profile(D,step_edges.min(axis=1),earth,[H[0],H[-1]],cfg["grade_pct"],{**cfg,"rest_length_m":length},crossfall=cross,tie_grades=tie)
        if profile is None:raise ValueError("Insufficient trail run")
        design=profile[:,None]+cross
        high=abs(design-earth).max(axis=1)>tier
        u=np.arange(9)/9
        def dense(a):
            return (a[:-1,None]+np.diff(a,axis=0)[:,None]*u.reshape((1,-1)+(1,)*(a.ndim-1))).reshape((-1,)+a.shape[1:])
        dz=dense(design)-f.sample(z,o,step,dense(strip).reshape(-1,2))[0].reshape(-1,len(span))
        grades=abs(np.diff(design,axis=0))/step_edges
        variants[str(n)]=dict(rest_m=length,peak_m=float(abs(dz).max()),excess_m=float(np.diff(D)@(high[:-1]|high[1:])),grade_pct=float(grades.max()*100),
          rest_chain_m=stops.tolist(),min_radius_m=float(radius.min()))
        if n==min(c["string_sizes"]):
            s.plot["tread"]=(profile,slope,design)
            variants[str(n)]["weak_crossfall_m"]=float(np.diff(D)@(abs(slope[:-1])<.03))
            variants[str(n)]["uphill_crossfall_m"]=float(np.diff(D)@((natural*slope)[:-1]<0))
            # Length where the low edge still sits inside a cut, requiring an outlet.
            lip=np.where(slope>0,0,-1)
            j=np.arange(len(D))
            cut=earth[j,lip]-design[j,lip]
            variants[str(n)]["trapped_edge_m"]=float(np.diff(D)@(cut[:-1]>0))
            variants[str(n)]["landing_min_m"]=float(design[D<=length].min())
            variants[str(n)]["first_unloaded_grade_pct"]=float(100*(profile[1]-profile[0])/D[1])
    return variants


def crossing(s,c):
    report=hy.bridge(s)
    cfg=s.cfg["bridge"]
    freight=s.spec["infrastructure"]["freight"]
    deck=s.spec["enlargement"]["human_scale_caps_m"]["bridge_deck_width_m"]
    report["clear_side_m"]=(deck-s.spec["access_options"]["envelope"]["pack_clear_m"])/2
    for side,row in report["approaches"].items():
        D,p,ground,H=s.plot["approaches"][side]
        xy=p*s.factor
        v=np.gradient(xy,axis=0)
        norm=v[:,::-1]*[-1,1]/f.norm(v)[:,None]
        w=freight["road_width_primary_m"]
        span=np.linspace(-w/2,w/2,11)
        height=H[:,None]-abs(span)*c["bridge_crown_pct"]/100
        strip=xy[:,None,:]+norm[:,None,:]*span[None,:,None]
        edge_grade=abs(np.diff(height,axis=0))/f.norm(np.diff(strip,axis=0))
        low=height.min(axis=1)
        depths=[]
        for sign in (-1,1):
            ground_out=s.ground((xy[:,None,:]+sign*norm[:,None,:]*(w/2+np.arange(1,7))[None,:,None])/s.factor)
            depths.append(float((low[:,None]>ground_out).all(axis=1).mean()))
        row.update(edge_pct=float(edge_grade.max()*100),crowned_peak_m=float(abs(height-ground).max()),low_m=float(low.min()),
            low_chain_m=float(D[low.argmin()]),open_sides_share=depths,bridge_end_grade_pct=float(100*(H[1]-H[0])/D[1]))
    t=s.spec["access_options"]["routes"]["pack"]["carrier"]
    single=c["animal_kg"]+c["tack_kg"]+t["dense_kg"]/t["animals"]
    report["animal_mass_kg"]=single
    report["group_static_kn"]={str(n):n*single*9.81/1000 for n in c["string_sizes"]}
    report["pitch_occupancy"]=math.floor(report["span_pitch_m"]/c["pitch_m"])+1
    for name,(d,p,_,_) in s.plot["approaches"].items():
        report["approaches"][name]["bounds"]=op.bound_hits(s,p*s.factor,freight["road_width_primary_m"]/2,prefixes=OBSTACLES+("WalkwayCWall","Stonewall"))
    return report


OBSTACLES=("Rock","DirtCliff","MountainTrim","Tree","WRFence","Farmhouse","Cabin","WRStable","WRHouse")

def yard_plan(s,c,pad):
    cfg=s.spec["access_options"]
    w,h=cfg["yard"]["size_m"]
    area=0
    for k,(x,y,a,b) in c["zones"].items():
        if not(-w/2<=x<x+a<=w/2 and -h/2<=y<y+b<=h/2):raise ValueError("Outside yard")
        for name,(u,v,m,n) in c["zones"].items():
            if k!=name and x<u+m and x+a>u and y<v+n and y+b>v: raise ValueError("Yard overlap")
        area+=a*b
    origin,z,step,*_=s.plot["haul_surface"]
    mid=np.asarray(pad["centre_m"])
    x,y=np.meshgrid(np.linspace(-w/2,w/2,int(w*2+1)),np.linspace(-h/2,h/2,int(h*2+1)))
    pts=mid+np.c_[x.ravel(),y.ravel()]
    target=pad["level_m"]-y.ravel()*c["yard_grade_pct"]/100
    diff=target-f.sample(z,origin,step,pts)[0]
    road=np.array(pad["road_m"])
    ground=f.sample(z,origin,step,road[None,:])[0][0]
    edge=target.min()
    spur_length=pad["spur_m"]
    half=s.spec["infrastructure"]["freight"]["road_width_primary_m"]/2
    xx,yy=np.meshgrid(np.linspace(-half,half,11),np.linspace(0,spur_length,25))
    spur=road+np.c_[xx.ravel(),-yy.ravel()]
    depths=ground+(edge-ground)*yy.ravel()/spur_length-f.sample(z,origin,step,spur)[0]
    return dict(**pad,zoned_m2=area,tie_slots=int(c["zones"]["ties"][2]/c["tie_spacing_m"]),
        surface_peak_m=float(abs(diff).max()),spur_peak_m=float(abs(depths).max()),spur_grade_pct=float((edge-ground)*100/spur_length),
        obstructions=op.bound_hits(s,np.vstack([pts,spur]),.4,prefixes=OBSTACLES),
        pad_lps=storm(area,c["runoff"]),roof_lps=storm(math.prod(s.cal["cottage_pad_m"])*len(c["homes"]["candidates"]),{**c["runoff"],"coefficient":1}))


def storage(row,t,turn,c):
    kg=row["lot"]["kg"]
    amounts=[sum(v for k,v in kg.items() if k!="hay"),kg["hay"]]
    hay=math.ceil(kg["hay"]/t["hay_payload_kg"])
    n=turn["lower_loads"]
    types=np.diff(np.arange(n+1)*hay//n)
    days=turn["last_day"]
    peaks=[]
    remaining={}
    for group,mass in enumerate(amounts):
        arrivals=np.zeros(days)
        receipts=np.flatnonzero(types==group)
        arrivals[receipts]=mass/len(receipts)
        shipped=np.zeros(days)
        slots=turn["dates"][group]
        np.add.at(shipped,slots,mass/len(slots))
        before=arrivals.cumsum()-np.r_[0,shipped.cumsum()[:-1]]
        if min(before-shipped)<-1e-6 or abs(before[-1]-shipped[-1])>1e-6:raise ValueError("Stock mismatch")
        peaks.append(before)
    opened=365-t["bulk_closed_days"]
    starts=np.arange(t["lots"])*opened//t["lots"]
    for k,total in row["kg"].items():
        opening=row["initial_buffer"]["kg"][k]
        winter=opening/t["buffer_days"]
        summer=(total-winter*(365-opened))/opened
        loads=turn["dates"][int(k=="hay")]
        receipt=np.zeros(365)
        np.add.at(receipt,(starts[:,None]+loads).ravel(),kg[k]/len(loads))
        reserve=opening+np.cumsum(receipt-np.where(np.arange(365)<opened,summer,winter))
        remaining[k]=float(reserve.min()/summer)
    area=lambda k:math.prod(c["zones"][k][2:])*c["stack_height_m"]*c["stack_use"]
    return dict(peak_kg=float((peaks[0]+peaks[1]).max()),dense_peak_kg=float(max(peaks[0])),hay_peak_kg=float(max(peaks[1])),
        hay_capacity_kg=area("hay")*min(c["hay_density_kg_m3"]),goods_capacity_kg=area("goods")*c["dense_bulk_kg_m3"],reserve_days=remaining)


def commerce(case,workers,wood,mech,land,garden,pad,route,bridge):
    c=case["fieldwork"]
    t=case["provisioning"]["traffic"]
    ha=wood["land"]["screens"]["wider"]["ha"]-route["clearing_ha"]["wider"]-pad["area_m2"]/10000
    prod=op.production(case,wood,mech,ha)
    scenarios={}
    for name,days in c["workdays"].items():
        spec=deepcopy(case)
        cfg=spec["access_options"]["routes"]["pack"]
        cfg["workdays"]=days
        carrier=cfg["carrier"]
        count=carrier["animals"]
        if name=="lighter":carrier["hay_kg"]=count*c["lighter_hay_kg"]
        row=food.year(spec,garden,**spec["provisioning"]["tests"]["contract"])
        normal=op.balance(spec,workers,prod,land,garden,"pack",route)
        high=op.balance(spec,workers,prod,land,garden,"pack",route,high=True)
        turn=normal["turn"]
        store=storage(row,t,turn,c)
        hire=c["hire_d"]*count*len(days)*t["lots"]
        feed=sum(v*row["prices"][k] for v,k in zip(t["visitor_oats_hay_kg"],["oats","hay"],strict=True))
        idle=t["lots"]*(max(days)-len(days))*(carrier["handlers"]*row["prices"]["farm"]+count*feed)
        onboard=carrier["hay_kg"]/count
        team=spec["northern_freight"]["team"]
        link=spec["hydrology"]["bridge"]["opening_m"]+sum(r["length_m"] for r in bridge["approaches"].values())
        cycle=turn["cycle_min"]+link*.06*(1/team["loaded_kmh"]+1/team["return_kmh"])+2*c["stagger_min"]
        scenarios[name]=dict(turn=turn,storage=store,hay_kg=onboard,hire_d=hire,
            required_m3=[onboard/rho for rho in c["hay_density_kg_m3"]],peak_hay_m3=store["hay_peak_kg"]/min(c["hay_density_kg_m3"]),
            high_before_hire_d=high["min_net_d"],high_with_idle_d=high["min_net_d"]-idle,normal_d=normal["min_net_d"]-hire,
            high_d=high["min_net_d"]-hire,high_hire_and_idle_d=high["min_net_d"]-hire-idle,
            operating_cycle_min=cycle,remaining_shift_min=spec["provisioning"]["trade"]["hours_per_day"]*60-2*cycle)
    return scenarios


def street_line(s,c):
    """Street centreline from the north gate to the trader, with its graded level."""
    cfg=s.spec["northern_freight"]
    road=s.spec["infrastructure"]["freight"]
    keys=s.cal["road_chains"][0][::-1]
    p=np.array([s.point(k) for k in keys[:keys.index(c["street_end"])+1]])*s.factor
    d,approach,_,h=s.plot["approaches"]["village"]
    if not np.allclose(p[0],approach[-1]*s.factor):raise ValueError("Disconnected gate")
    v=approach[-1]-approach[-2]
    spline=f.CubicSpline(f.chain(p),p,bc_type=((1,v/f.norm(v)),"natural"))
    u=np.linspace(0,f.chain(p)[-1],math.ceil(f.chain(p)[-1]/s.spec["access_options"]["routes"]["pack"]["station_m"])+1)
    xy=spline(u)
    v=spline(u,1)
    normal=v[:,::-1]*[-1,1]/f.norm(v)[:,None]
    span=np.linspace(-.5,.5,11)*road["road_width_primary_m"]
    pts=xy[:,None]+normal[:,None]*span[:,None]
    earth=s.ground(pts/s.factor)
    chain=f.chain(xy)
    step=f.norm(np.diff(pts,axis=0)).min(axis=1)
    crown=-abs(span)[None,:]*c["bridge_crown_pct"]/100
    tie=(h[-1]-h[-2])/(d[-1]-d[-2]),0
    grade,_,_=f.profile(chain,step,earth-crown,(h[-1],c["unload_level_m"]),road["max_cart_grade_pct"],cfg,tie_grades=tie)
    if grade is None:raise ValueError("Street connection too short")
    delta=grade[:,None]+crown-earth
    s.plot["street_link"]=xy
    s.plot["street_level"]=grade
    return xy,grade,delta,earth,chain,step,crown

def street_link(s,c):
    xy,grade,delta,earth,chain,step,crown=street_line(s,c)
    road=s.spec["infrastructure"]["freight"]
    return dict(length_m=float(chain[-1]),trader_gap_m=float(f.norm(xy[-1]-s.point(c["trader"])*s.factor)),natural_peak_pct=float(max(abs(np.diff(earth[:,5]))/np.diff(chain))*100),
        low_m=float(grade.min()+crown.min()),edge_grade_pct=float(max(abs(np.diff(grade))/step)*100),
        cut_m=float(-delta.min()),fill_m=float(delta.max()),bounds=op.bound_hits(s,xy,road["road_width_primary_m"]/2,prefixes=OBSTACLES+("Stonewall",)))

def physical(s, pad, route):
    cfg = s.spec["fieldwork"]
    treads = trail(s, cfg)
    rain = runoff(s, cfg["runoff"])
    report = dict(
        yard=yard_plan(s, cfg, pad),
        trail=treads,
        route_length_m=route["run_m"],
        trail_bounds=op.bound_hits(
            s,
            s.plot["pack_trace"][1],
            s.spec["access_options"]["envelope"]["pack_clear_m"] / 2,
            prefixes=OBSTACLES,
        ),
        runoff=rain,
        drains=drain_network(s, cfg["runoff"], rain),
        bridge=crossing(s, cfg),
        street=street_link(s, cfg),
        village=village(s),
    )
    report["rock"] = rocks(s, cfg, pad, report["village"]["houses"])
    return report


def rocks(s, cfg, pad, houses):
    """Test every route and plot against the real rock and cliff shapes."""
    opt = s.spec["access_options"]
    limit = cfg["rock_limit_m"]
    trail = cliffs.survey(s, opt["routes"]["pack"]["rock_search"]["box_m"])
    town = cliffs.survey(s, cfg["village_box_m"])
    width = s.spec["infrastructure"]["freight"]["road_width_primary_m"]
    D, xy = s.plot["pack_trace"][:2]
    street = s.plot["street_link"]
    out = dict(
        trail=cliffs.clearance(trail, D, xy, opt["envelope"]["pack_clear_m"], limit),
        street=cliffs.clearance(town, f.chain(street), street, width, limit),
    )
    for side, (_, p, *_rest) in s.plot["approaches"].items():
        p = p * s.factor
        out[f"bridge_{side}"] = cliffs.clearance(town, f.chain(p), p, width, limit)
    w, h = opt["yard"]["size_m"]
    x, y = np.meshgrid(np.linspace(-w / 2, w / 2, 41), np.linspace(-h / 2, h / 2, 41))
    out["yard"] = cliffs.footprint(trail, np.array(pad["centre_m"]) + np.stack([x, y], -1), limit)
    for k, home in enumerate(houses):
        a, b, w, h = home["plot"]
        grid = np.stack(np.meshgrid(np.linspace(a, a + w, 41), np.linspace(b, b + h, 41)), -1)
        out[f"home_{k + 1}"] = cliffs.footprint(town, s.plot["village_world"](grid) * s.factor, limit)
    return out


def run(city):
    s, folder = f.build(city)
    base = f.screen(s)
    pad, roads = op.routes(s, base)
    district, wood, _ = woodland.run(city, region=s.spec["livelihood"]["region"])
    garden = food.farmland(district)["garden_ha"]
    mix = s.spec["access_options"]["stages"][s.spec["fieldwork"]["stage_index"]]
    s.spec, workers = op.stage(s.spec, mix)
    data = physical(s, pad, roads["pack"])
    data["residents"] = s.spec["enlargement"]["target_population"]
    data["carrier"] = commerce(
        s.spec, workers, wood, woodland.mill(district), live.network(district),
        garden, pad, roads["pack"], data["bridge"],
    )
    (folder / "fieldwork.json").write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf8"
    )
    draw(s, data, folder)
    return data


def draw(s, data, folder):
    from matplotlib.collections import LineCollection
    from matplotlib.colors import LightSource
    from matplotlib.figure import Figure

    paper, ink, muted, green, red, blue = "#fbfaf4", "#173936", "#47615b", "#007365", "#b43e27", "#1f6f97"
    fig = Figure(figsize=(15, 9), dpi=130, facecolor=paper)

    def note(x, y, text, size=11, color=ink, bold=False):
        fig.text(x, y, text, fontsize=size, color=color, weight="bold" if bold else "normal")

    drains = data["drains"]
    name = s.spec["meta"]["display_name"].upper()
    note(0.045, 0.94, f"{name}    /    FIRST {data['residents']} RESIDENTS    /    DESIGN TRIAL", 11, green, True)
    note(0.045, 0.88, "Can the trail stay dry and the new homes fit?", 24, ink, True)
    origin, z, step, *_ = s.plot["haul_surface"]
    xy = s.plot["pack_trace"][1]
    left = fig.add_axes([0.045, 0.13, 0.36, 0.68])
    lo, hi = xy.min(axis=0) - 45, xy.max(axis=0) + 45
    x = origin[0] + np.arange(z.shape[1]) * step
    y = origin[1] - np.arange(z.shape[0]) * step
    j = np.flatnonzero((x >= lo[0]) & (x <= hi[0]))
    i = np.flatnonzero((y >= lo[1]) & (y <= hi[1]))
    part = np.ix_(i, j)
    shade = LightSource(310, 45).hillshade(z[part], dx=step, dy=step)
    rgb = np.array([0.80, 0.83, 0.75]) + 0.2 * shade[:, :, None] - 0.1
    rgb[s.plot["wood"][0][part]] = [0.45, 0.70, 0.80]
    left.imshow(np.clip(rgb, 0, 1), extent=(x[j[0]], x[j[-1]], y[i[-1]], y[i[0]]))
    left.plot(*xy.T, color=ink, lw=2.2)
    placed = [r["outlet"] for r in drains["sections"] if r["outlet"]]
    left.add_collection(LineCollection([[o["start_m"], o["end_m"]] for o in placed], colors=blue, linewidths=2))
    D = s.plot["pack_trace"][0]
    fords = [r for r in drains["sections"] if r["total_lps"][-1] > r["local_cap_lps"]]
    for r in fords:
        k = np.searchsorted(D, r["start_m"] + s.spec["fieldwork"]["runoff"]["reach_m"] / 2)
        left.scatter(*xy[min(k, len(xy) - 1)], s=95, color=red, edgecolor=paper, zorder=5)
    left.scatter(*xy[0], s=60, color=ink, zorder=6)
    left.scatter(*xy[-1], s=70, marker="s", color=ink, zorder=6)
    left.set_axis_off()
    note(0.045, 0.825, "Pack trail and drains", 14, ink, True)
    note(0.045, 0.085, "Circle   /   bridge end        Square   /   valley yard        Red   /   stone ford needed        Blue   /   drain outlet", 10.5, muted)

    height, hull, street, _, blocked, pads, taps, _ = s.plot["settlement"]
    right = fig.add_axes([0.44, 0.36, 0.52, 0.45])
    plan = np.full((*hull.shape, 3), [0.90, 0.89, 0.83])
    plan[hull] = [0.82, 0.85, 0.76]
    plan[blocked] = [0.66, 0.64, 0.58]
    plan[street] = [0.95, 0.90, 0.76]
    plan[np.logical_or.reduce(pads)] = [0.0, 0.45, 0.40]
    right.imshow(plan, origin="lower")
    right.contour(height, levels=12, colors=ink, linewidths=0.35, alpha=0.3)
    right.scatter(*np.array(taps).T, color=blue, s=55, zorder=5, edgecolor=paper)
    for home in data["village"]["houses"]:
        for key, color in (("street", ink), ("tap_path", blue)):
            if home[key]:
                right.plot(*np.array(home[key]["path"]).T, color=color, lw=1.6)
    right.set_axis_off()
    note(0.44, 0.825, "Four new homes, footpaths and taps", 14, ink, True)
    note(0.44, 0.335, "Green   /   homes        Blue   /   taps and water walks        Grey   /   existing features to keep clear", 10.5, muted)
    split = data["carrier"]["split"]
    for n, (label, value) in enumerate(
        [
            ("Busy inn, 4d per horse", split["high_d"]),
            ("Same, paying carrier for idle days", split["high_hire_and_idle_d"]),
            ("Busy inn, 2d per horse", split["normal_d"]),
        ]
    ):
        yy = 0.235 - n * 0.045
        note(0.44, yy, label, 12)
        note(0.70, yy, f"{value:+,.0f}d", 13, red if value < 0 else green, True)
    note(0.44, 0.285, "Worst yearly balance after animal hire", 14, ink, True)
    note(0.80, 0.285, "Trail drainage", 14, ink, True)
    for n, line in enumerate(
        [f"{drains['outlets']} outlets", f"{len(fords)} stone fords", f"{drains['fast_sections']} stone-lined sections"]
    ):
        note(0.80, 0.235 - n * 0.045, line, 12)
    note(0.045, 0.045, "Proposed layout on game terrain. Ground, water supply, riders and carriers are not verified.", 11, red)
    fig.savefig(folder / "fieldwork.png")


if __name__ == "__main__":
    run(sys.argv[1])
