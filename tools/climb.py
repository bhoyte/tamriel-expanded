"""Longitudinal profile for the designed approach. Coordinates are in design metres."""
import numpy as np


def profile(folder, stats):
    with np.load(folder/'land.npz') as survey:
        chain=survey['chain']
        z=survey['main'][:,2]
    end=next(p['chain_m'] for p in stats['road_stations'] if p['source']=='WhiterunMainGateRef')
    start=end-stats['approach_m']
    if start<0 or chain[-1]<end or not np.all(np.diff(chain)>0):
        raise ValueError('Invalid approach stations')
    if abs(np.interp(end,chain,z)-np.interp(start,chain,z)-stats['rise_m'])>.1:
        raise ValueError('Profile disagrees with survey')
    # On a piecewise-linear road the largest rise occurs when an endpoint hits a knot.
    width=10.
    left=end-50
    stations=np.unique(np.clip(np.r_[chain,chain-width],left,end-width))
    rises=np.interp(stations+width,chain,z)-np.interp(stations,chain,z)
    i=rises.argmax()
    s=stations[i]
    baseline=np.interp(left,chain,z)
    def x(t):return 50+(t-left)*10
    def y(t):return 151-(np.interp(t,chain,z)-baseline)*15
    def line(a,b):
        samples=np.r_[a,chain[(chain>a)&(chain<b)],b]
        return ' '.join(f'{x(t):.2f},{y(t):.2f}' for t in samples)
    grade=rises[i]*100/width
    return f"""
    <div class="grid" style="margin:30px 0 14px"><div>
    <div class="eyebrow">Road profile &nbsp; / &nbsp; Final 50 m</div>
    <h3>Where should the wagons unload?</h3>
    <p>The steepest ten metres of this stretch climb <b>{rises[i]:.2f} m</b>, a grade of <b>{grade:.1f}%</b>.
    That stretch begins {end-s:.0f} m before the gate. Compare a receiving yard below the climb with hauling every load into the market.</p>
    <p class="note">The profile follows the proposed road centreline before paving. Vehicle loads, traction and journey times are still open questions.</p>
    </div><div>
    <svg viewBox="0 0 600 208" style="width:100%" role="img" aria-label="Designed grade on the last 50 metres. The steepest ten metres climb {rises[i]:.2f} metres.">
    <path fill="#e4e0d1" d="M50,151 L{line(left,end)} V151Z"/>
    <polyline points="{line(left,end)}" stroke="#244643" stroke-width="3" fill="none"/>
    <polyline points="{line(s,s+width)}" stroke="#b65a24" stroke-width="6" fill="none"/>
    <g font-size="16" fill="#26403f">
    <text x="50" y="30" fill="#994719" font-weight="bold">{grade:.1f}% over 10 m</text>
    <path d="M182 26 L{x(s+5):.1f} {y(s+5)-9:.1f}" stroke="#b65a24" fill="none"/>
    <text x="550" y="{y(end)-12:.1f}" text-anchor="end">Gate +{np.interp(end,chain,z)-baseline:.1f} m</text>
    <text x="50" y="174">50 m left</text>
    <text x="550" y="174" text-anchor="end">0 m</text>
    <text x="300" y="200" text-anchor="middle" font-size="14">Vertical scale exaggerated 1.5×</text></g></svg>
    </div></div>"""
