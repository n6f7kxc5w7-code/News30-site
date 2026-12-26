"""Where the camera goes in the newer shots (scene.py has the first ones).

camera(kind, variant, u, c) → position, aim, lens, or None.
u: 0-1 through the shot. c: what the shot can look at:
  hip   the Runner's hip, smoothed        head  the Runner's head
  mid   the highlighted body part         orbit(center, azimuth, r, dz)
  az, close   from which side and how close to look at that part
  size  the object: L, W, H in metres, at c["y"] (its near end), "long" or not
  crowd half width, length and depth of the crowd or the stacks
"""
import math
import numpy as np
from motion import smoothstep as S

V = lambda *a: np.array(a, float)
TAN = 18 / 50                      # half the frame height at 50 mm, at 1 m

def fit(h, frac=.50): return h / (2 * TAN * frac)      # distance at which h fills frac of the height

def camera(kind, var, u, c):
    hip, e = c["hip"], S(0, 1, u)
    if kind == "fans":      # along the stands, over the heads and phone lights
        n = c.get("night"); 
        if not n: return hip + V(-2.2, 2.6, .4), hip + V(0, -9, 3.2), 40
        q, m = n["side"], -1 if var % 2 else 1; q = q * [m, 1, 1]; y = hip[1] - 9 + 5 * u; return V(q[0] * .66, y + 5, 2.4 + .8 * u), V(q[0] + m * -n["depth"] * .40, y - 7 + 3 * u, q[2] + n["top"] * .30), 62
    if kind == "board":     # the scoreboard, pushing in
        n = c.get("night"); 
        if not n: return hip + V(-1.4, 2.8, -.2), hip + V(0, -8, 3.2), 40
        b, d = n["board"], 56 * n["k"]; m = .62 if var % 2 else 1; return b + V(d * (.30 if var % 2 else -.34) * (1 - .3 * u), d * (.95 - .16 * u) * m, -min(b[2] - 2, .36 * d) * m), b + V(0, 0, -3.4 * n["k"] * m), 50
    if kind == "feet":      # at ground level, beside the foot that lands
        q = c["foot"]; return V(q[0] - 1.05 + .18 * u, q[1] - 1.15 + .35 * u, .16 + .05 * u), V(q[0], q[1] + .02, .17), 46
    if kind == "recovery": return hip + V(-1.75 + .9 * u, 2.7 - .15 * u, -.10), hip + V(0, 0, .02), 40      # from behind, where most of it is
    if kind == "figures": return hip + V(1.3 - 1.2 * u, -3.4 + .25 * u, .30), hip + V(0, 0, .10), 38
    if kind == "clash": a = math.radians(-24 + 20 * u); r = 7.4 - 3.9 * S(0, .62, u); y = -.12 + (1.0 * min(.6, hip[1]) if u > .46 else 0) * S(.46, .8, u); return V((-1 if c["low"] else 1) * r * math.cos(a), y + r * math.sin(a), .80 + .08 * u), V(0, y, .86 - .10 * u), 50
    if kind == "down": return ((V(-2.35 + .25 * u, -1.75 + .1 * u, .78), V(0, -.22, .36), 46), (V(-1.1, -2.5 + .2 * u, .42), V(0, -.2, .42), 46))[var % 2]
    if kind == "stand": return ((hip + V(-1.0 + .1 * u, -2.85 + .45 * u, .16), hip + V(0, 0, .20), 40), (hip + V(-2.6, -.95 + .5 * u, .10), hip + V(0, -.05, .16), 42), (hip + V(1.15, -2.2 + .1 * u, -.25 + .1 * u), hip + V(0, 0, .28), 38))[var % 3]
    if kind == "scan": return c["orbit"](c["chest"], -52 - 34 * u, 3.0 - .75 * u, .02), c["chest"], 50
    if kind in ("organ", "trouble"):
        m, r = c["mid"], c["close"]; az = c["az"]
        return ((c["orbit"](m, az - 22 + 34 * u, r * (1.18 - .22 * u), .02), m, 50), (c["orbit"](m, az + 34 - 28 * u, r * (1.0 - .12 * u), .10 * r), m, 50), (c["orbit"](m, az - 6 + 14 * u, r * (.86 - .16 * u), -.06 * r), m, 50))[(var + (kind == "trouble")) % 3]
    if kind == "among": return ((hip + V(-.10, -2.35 + .25 * u, .52), hip + V(.02, .4, .18), 34), (hip + V(.62 - .1 * u, -2.0 + .1 * u, -.10), hip + V(-.04, .4, .26), 32))[var % 2]
    if kind in ("many", "above"):
        w, f, b = c["crowd"]; h = max(1.8, c.get("tall", 1.8)); g = c.get("grow", 1.0) if kind == "many" else 1.0; reach = max(6.0, 1.12 * (f + b)); tilt = math.radians(27 if kind == "many" else 40 + 12 * u)
        d1 = max(2 * w / (2 * TAN * .5625 * .92), (f + b) * math.sin(tilt) / (2 * TAN * .62)); d = 3.4 * (d1 / 3.4) ** (S(0, 1, .08 + .92 * g) if kind == "many" else 1 - .06 * u)
        k = (d - 3.4) / max(.01, d1 - 3.4); aim = V(0, -(f - b) / 2 * k * .92, 1.05 * (1 - k)); a = math.radians((8 if kind == "many" else -14 + 22 * u)); t2 = math.radians(6) * (1 - min(1, 3 * k)) + tilt * min(1, 3 * k)
        # Aim a little below the middle, so the captions cover empty ground.
        return aim + d * V(-math.sin(a) * math.cos(t2), -math.cos(a) * math.cos(t2), math.sin(t2)), aim - V(0, .0, .06 * d * min(1, 2 * k)), 50
    if "size" not in c: return None
    L, W, H, near = c["size"]; far = near - L; long = L > 1.6 * H
    if kind == "meet":       # behind the Runner, the thing towering over them
        return ((hip + V(-.9 - .2 * u, 3.1 + .5 * u, -.25), hip + V(.15, -4, 1.0 + 1.1 * e), 30), (hip + V(1.3, 2.3 + .6 * u, -.62), hip + V(-.15, -4, 1.7 + .9 * e), 27), (hip + V(-1.0 + .1 * u, -2.5 + .3 * u, .1), hip + V(0, 0, .32), 38))[var % 3]
    cx, cy = 0., (near + far) / 2
    if kind == "rise":
        if long: d = fit(L * .9, .58); p1 = V(-d * .62, near + d * .40, d * .42); t1 = V(0, cy, H * .2 - .035 * d)
        else: d = fit(H, .46); p1 = V(-d * .42, near + d * .90, H * .30 + 1); t1 = V(0, cy * .5, H * .26)
        p0, t0 = hip + V(-1.3, 2.7, -.1), hip + V(.1, -3, .7); k = S(0, .92, u); g = k ** 2.2 if d > 40 else k; return p0 + (p1 - p0) * g, t0 + (t1 - t0) * (k ** .7 if not long else g), 50
    if kind == "compare":    # straight from the side; long things from above
        if long: d = max(fit(L * 1.12, .62), 2 * c["width"] / (2 * TAN * .5625 * .86)); mid = V(c["mx"], (c["top"] + far) / 2 - .05 * L, 0); return mid + V(.0, .10 * d, d * (1.06 - .06 * u)), mid + V(0, .085 * d, 0), 50
        d = max(fit(H, .36), c["width"] / (2 * TAN * .5625 * .82)); mid = V(0, c["my"], H / 2 - .21 * TAN * d); return mid + V(-d * (1.05 - .05 * u), 0, mid[2] + H * .02), mid, 50
    if kind == "around":
        if long: a = math.radians(62 - 24 * u); r = max(W, 3) * .5 + L * .72; m = -1 if var % 2 else 1; return V(-m * r * math.cos(a), cy + r * math.sin(a), H * .6 + L * .13), V(0, cy + L * .06, H * .30 - L * .03), 44
        a = math.radians(30 + 40 * u); r = max(W, H * .30) + H * .22; z = H * (.50 + .42 * e) if var % 2 == 0 else H * .10; return V(-r * math.cos(a), cy + r * math.sin(a), z), V(0, cy, H * (.62 + .16 * e) if var % 2 == 0 else H * .42), 38
    return None


BIG = ("flight", "cash", "versus", "daze", "rise", "many", "above", "compare", "around", "flow")       # already moving a lot
def beside(kind, u, head, mid):
    """The shots with a card on them. The card never covers his head:
    figures: close, head at the top, the card goes across his chest;
    recovery: from behind, the injured part between the card and the captions,
    so near that his head is above the card or outside the picture."""
    if kind == "figures": px, y, at, way_, lens = 980., 455., np.array(head, float), V(.95 - .85 * u, -2.35, .22), 45
    else: z = head[2] - .13 - mid[2]; px, y, at, way_, lens = max(820., 730. / z if z > .3 else 0., 820. + 1900. * (.6 - mid[2])), 1010. if z > .3 else 1055., np.array(mid, float), V(-1.75 + .9 * u, 2.7, -.05), 45
    d = 1920. / px * lens / 36; aim = at - V(0, 0, (960. - y) / px); return aim + way_ / np.linalg.norm(way_) * d, aim, lens
def framed(pos, aim, lens, who, whole):
    """Turns the camera just enough that he stays in the picture: who is where
    he stands (x, y), whole whether his feet must be seen too."""
    pos, aim = np.array(pos, float), np.array(aim, float); f = aim - pos; d = float(np.linalg.norm(f)); yaw, pitch = math.atan2(f[1], f[0]), math.asin(f[2] / d); g = np.array([who[0], who[1], 0.]) - pos; flat = math.hypot(g[0], g[1])
    side = math.atan(18 / lens * .5625 * .66); off = (math.atan2(g[1], g[0]) - yaw + math.pi) % (2 * math.pi) - math.pi
    if side < abs(off) < 1.2: yaw += off - math.copysign(side, off)
    if whole and flat > 5: low = math.atan(18 / lens * .84); down = pitch - math.atan2(g[2], flat); pitch -= max(0, down - low)
    return pos, pos + d * V(math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch))
def alive(sh, t, dur, pos, aim, lens, mid):
    """No camera is ever still: every shot drifts, circles and breathes, and
    some whip in, tilt, shake or dive. → position, aim, lens, roll (degrees)

    sh: closer: the same view, cut in; whip (-1/1) turns in fast from the side; dutch: degrees of tilt;
    hit: 0-1, when the blow lands; dive: ends by flying at the body part;
    emerge: starts right at it and pulls back; punch: seconds of a snap zoom."""
    pos, aim = np.array(pos, float), np.array(aim, float); big = sh["kind"] in BIG; u = min(1, max(0, t / max(dur, .01))); n = sh.get("line", 0); sgn = 1 if n % 2 else -1; z = n * 1.7; roll = float(sh.get("dutch", 0)); d = float(np.linalg.norm(aim - pos))
    def spin(v, a): c, s = math.cos(a), math.sin(a); return V(c * v[0] - s * v[1], s * v[0] + c * v[1], v[2])
    pos = aim + spin(pos - aim, math.radians(sgn * (2.5 if big else 7) * (u - .5))) * (1 if big else 1.03 - .07 * u)
    k = d * (.0022 if big else .0075 if sh["kind"] in ("sprint", "feet", "pullup") else .0045); aim = aim + V(math.sin(2.3 * t + z) + .5 * math.sin(5.1 * t + 2 * z), 0, math.sin(2.9 * t + 1.3 * z) + .5 * math.sin(6.3 * t)) * k; roll += (.25 if big else .6) * math.sin(1.7 * t + z)
    if sh.get("whip"): aim = pos + spin(aim - pos, math.radians(26 * sh["whip"]) * (1 - min(1, t / .24)) ** 3)
    if sh.get("shakeat") is not None and t >= sh["shakeat"]: q = t - sh["shakeat"]; e = math.exp(-6.5 * q); aim = aim + V(math.sin(47 * q), 0, math.sin(39 * q + 1)) * d * .028 * e; roll += 3.2 * e * math.sin(33 * q + .6); pos = pos + (aim - pos) * .12 * (1 - math.exp(-14 * q))
    # Through the skin: fly at the spot, and come out of it on the other side.
    way = lambda: (pos - mid) / max(1e-6, np.linalg.norm(pos - mid))
    if sh.get("dive"): q = max(0., (t - (dur - .36)) / .36) ** 2.4; pos = pos + (mid + way() * .20 - pos) * q; aim = aim + (mid - aim) * min(1, q * 2.5)
    if sh.get("emerge"): q = (1 - min(1, t / .42)) ** 2.6; pos = pos + (mid + way() * .22 - pos) * q; aim = aim + (mid - aim) * min(1, q * 2)
    if sh.get('closer'): lens = lens * 1.32      # a cut to the same view, nearer
    if pos[2] < .10 and sh["kind"] != "flow": pos[2] = .10      # the blood vessel is below the floor
    return pos, aim, lens, roll
