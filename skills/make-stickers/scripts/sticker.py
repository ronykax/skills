"""
sticker.py - the make-stickers generator. Python standard library only.

This file is the style. Line weight, wobble, light, shading, canvas and palette
are constants, so every sticker drawn with the same STYLE version matches every
other one. Do not add options that change the look.

    import sys; sys.path.insert(0, "<skill>/scripts")
    from sticker import Sticker, tones, PATTERN

    s = Sticker("bee", tilt=-6, seed=4)
    body = tones("honey")
    torso = s.part([(4, 12), (8, 7), (15, 7), (19, 12), (15, 17), (8, 17)], body, shadow=1.3)
    s.line([(9, 8), (8.6, 16)], PATTERN, 1.6, taper="round", on=torso)
    s.eye(14.5, 11, 0.7)
    s.save("bee.svg")
"""

import colorsys
import math
import os
import random
import re

STYLE = 1                # bump only when the look changes; projects pin a version
LIGHT = (-0.55, -0.83)  # toward the light (top-left), for every sticker
LONG_SIDE = 24          # canvas long side
MARGIN = 0.6            # empty space around the drawing
WOBBLE = 0.12           # edge wobble of parts
SPOT_WOBBLE = 0.07      # edge wobble of spots
LIMB_OUTLINE = 0.3      # outline of limbs
EYE = "#2E2A26"
BLUSH = "#F2A99A"
PATTERN = "#6E4A33"     # dark marks painted on a surface: stripes, seeds, spots
WHITE = "#FFFFFF"

# The only fills the style uses. Each name gives a whole tonal family.
PALETTE = {
    # greens
    "leaf": "#9CC873", "sage": "#7FB98A", "moss": "#B5CF6B", "mint": "#A8DCC4",
    # pinks and reds
    "rose": "#F29BB4", "tomato": "#E2654F", "peach": "#F0A08C",
    # blues
    "sky": "#A9C6EA", "denim": "#8FB8D8", "ice": "#CFE6F2",
    # yellows and oranges
    "honey": "#F4C760", "apricot": "#F2B35E", "caramel": "#D99358",
    # purples
    "lavender": "#B6A3DC", "violet": "#9C8CCB",
    # neutrals
    "cream": "#F4E5C9", "sand": "#E8D6B9", "wood": "#B08A68", "cocoa": "#8A5D3F", "stone": "#B9B4AE",
}


# --------------------------------------------------------------------------- color

def _rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _hex(rgb):
    return "#%02X%02X%02X" % tuple(round(max(0, min(1, c)) * 255) for c in rgb)


def _hls(h):
    return colorsys.rgb_to_hls(*_rgb(h))


def _from_hls(h, l, s):
    return _hex(colorsys.hls_to_rgb(h % 1, max(0, min(1, l)), max(0, min(1, s))))


class Tones:
    """One color family: fill, line (outline), shade, light."""

    def __init__(self, name, fill, line, shade, light):
        self.name, self.fill, self.line, self.shade, self.light = name, fill, line, shade, light

    def __repr__(self):
        return f"Tones({self.name}: fill={self.fill}, line={self.line}, shade={self.shade}, light={self.light})"


def tones(name):
    """The tonal family of a palette color, e.g. tones("leaf").

    The outline is the same hue, much darker and slightly less saturated, which
    is what makes a sticker read as painted instead of clip-art.
    """
    if name not in PALETTE:
        raise ValueError(f"unknown palette color {name!r}; use one of: {', '.join(PALETTE)}")
    fill = PALETTE[name]
    h, l, s = _hls(fill)
    # Darkened yellows turn olive. Painters push yellow shadows toward orange.
    warm = -0.035 if 0.09 < h < 0.2 and s > 0.3 else 0.0
    return Tones(
        name,
        fill,
        _from_hls(h + warm, l - 0.24, s * 0.82),
        _from_hls(h + warm * 0.6, l - 0.085, s * 0.86),
        _from_hls(h, min(0.95, l + 0.13), min(1, s * 1.15)),
    )


def _allowed_colors():
    out = {EYE, BLUSH, PATTERN, WHITE}
    for n in PALETTE:
        t = tones(n)
        out |= {t.fill, t.line, t.shade, t.light}
    return out


def _check_color(c):
    if c.upper() not in _ALLOWED:
        raise ValueError(f"color {c} is not part of the style; use a Tones value, EYE, BLUSH, PATTERN or WHITE")
    return c.upper()


# ------------------------------------------------------------------------ geometry

def _rotate(p, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c)


def _catmull(P, closed=True, n=10):
    out, L = [], len(P)
    if L < 2:
        return list(P)
    rng = range(L) if closed else range(L - 1)
    for i in rng:
        if closed:
            p0, p1, p2, p3 = P[(i - 1) % L], P[i], P[(i + 1) % L], P[(i + 2) % L]
        else:
            p0, p1, p2, p3 = P[max(0, i - 1)], P[i], P[i + 1], P[min(L - 1, i + 2)]
        for j in range(n):
            t = j / n
            out.append(tuple(
                0.5 * (2 * p1[d] + (-p0[d] + p2[d]) * t
                       + (2 * p0[d] - 5 * p1[d] + 4 * p2[d] - p3[d]) * t * t
                       + (-p0[d] + 3 * p1[d] - 3 * p2[d] + p3[d]) * t ** 3)
                for d in (0, 1)))
    if not closed:
        out.append(tuple(P[-1]))
    return out


def _resample(pts, N, closed=True):
    seg = list(zip(pts, pts[1:] + ([pts[0]] if closed else [])))
    lens = [math.dist(a, b) for a, b in seg]
    total = sum(lens) or 1
    out, acc, k = [], 0.0, 0
    count = N if closed else N - 1
    for i in range(count):
        target = total * i / count
        while k < len(lens) - 1 and acc + lens[k] < target:
            acc += lens[k]
            k += 1
        a, b = seg[k]
        t = 0 if lens[k] == 0 else (target - acc) / lens[k]
        out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    if not closed:
        out.append(pts[-1])
    return out


def _normals(pts, closed=True):
    n = len(pts)
    ns = []
    for i in range(n):
        a = pts[(i - 1) % n] if closed else pts[max(0, i - 1)]
        b = pts[(i + 1) % n] if closed else pts[min(n - 1, i + 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        l = math.hypot(tx, ty) or 1
        ns.append((ty / l, -tx / l))
    if closed:
        area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
        if area < 0:  # make normals point outward for either winding
            ns = [(-x, -y) for x, y in ns]
    return ns


def _noise(rnd, N, k0=2, k1=7, closed=True):
    terms = [(k, rnd.uniform(0, 2 * math.pi), rnd.uniform(0.4, 1.0) / k ** 0.7) for k in range(k0, k1)]
    norm = sum(t[2] for t in terms) or 1
    span = N if closed else 2 * max(1, N - 1)
    return [sum(a * math.sin(2 * math.pi * k * i / span + ph) for k, ph, a in terms) / norm for i in range(N)]


def _offset(pts, ns, d):
    return [(x + nx * di, y + ny * di) for (x, y), (nx, ny), di in zip(pts, ns, d)]


def _inside(p, poly):
    x, y = p
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def _f(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    if s in ("-0", ""):
        return "0"
    return s.replace("0.", ".", 1) if s.startswith("0.") else s.replace("-0.", "-.", 1)


def _path(pts, closed=True, step=1):
    p = pts[::step] if step > 1 else pts
    if closed:
        n = len(p)
        mids = [((p[i][0] + p[(i + 1) % n][0]) / 2, (p[i][1] + p[(i + 1) % n][1]) / 2) for i in range(n)]
        d = f"M{_f(mids[-1][0])} {_f(mids[-1][1])}"
        for i in range(n):
            d += f"Q{_f(p[i][0])} {_f(p[i][1])} {_f(mids[i][0])} {_f(mids[i][1])}"
        return d + "Z"
    d = f"M{_f(p[0][0])} {_f(p[0][1])}"
    for q in p[1:]:
        d += f"L{_f(q[0])} {_f(q[1])}"
    return d


def _smooth(ctrl, sharp=()):
    """Catmull-Rom through the points; indices in `sharp` stay pointed corners."""
    sharp = sorted({i % len(ctrl) for i in sharp})
    if not sharp:
        return _catmull(ctrl)
    out = []
    for a, b in zip(sharp, sharp[1:] + [sharp[0] + len(ctrl)]):
        chain = [ctrl[i % len(ctrl)] for i in range(a, b + 1)]
        out += _catmull(chain, closed=False)[:-1]
    return out


def _wobbly(ctrl, N, wob, rnd, sharp=()):
    base = _resample(_smooth(ctrl, sharp), N)
    ns = _normals(base)
    lo, hi = _noise(rnd, N), _noise(rnd, N, 8, 15)
    return _offset(base, ns, [wob * a + wob * 0.45 * b for a, b in zip(lo, hi)])


def _ribbon(pts, widths, cap):
    """Polygon around an open polyline. cap='round' adds half-circle ends."""
    ns = _normals(pts, closed=False)
    left = _offset(pts, ns, [w / 2 for w in widths])
    right = _offset(pts, ns, [-w / 2 for w in widths])
    poly = list(left)
    if cap == "round":
        poly += _arc(pts[-1], ns[-1], widths[-1] / 2)
    poly += right[::-1]
    if cap == "round":
        poly += _arc(pts[0], (-ns[0][0], -ns[0][1]), widths[0] / 2)
    return poly


def _arc(c, n, r, k=7):
    a0 = math.atan2(n[1], n[0])
    return [(c[0] + r * math.cos(a0 + math.pi * i / k), c[1] + r * math.sin(a0 + math.pi * i / k)) for i in range(1, k)]


# --------------------------------------------------------------------------- items

class _Ctx:
    def __init__(self, sticker, T, scale, tilt):
        self.s, self.T, self.scale, self.tilt = sticker, T, scale, tilt
        self.defs = []

    def uid(self):
        self.s._uid += 1
        return f"{self.s.name}-{self.s._uid}"


class Part:
    """A filled shape with brush outline, rim shadow, highlights and optional texture."""

    def __init__(self, ctrl, t, shadow, highlights, texture, sharp=()):
        self.ctrl, self.t, self.sharp = [tuple(p) for p in ctrl], t, tuple(sharp)
        self.shadow, self.highlights, self.texture = shadow, highlights, texture
        self.children = []

    def bbox_points(self):
        return _smooth(self.ctrl, self.sharp)

    def render(self, ctx, rnd):
        N = 90
        ctrl = [ctx.T(p) for p in self.ctrl]
        # Outline weight follows part size: big masses get the full brush,
        # small parts (feet, drops, buttons) a thinner one, like a real pen.
        diag = math.dist((min(p[0] for p in ctrl), min(p[1] for p in ctrl)),
                         (max(p[0] for p in ctrl), max(p[1] for p in ctrl)))
        outline = max(0.42, min(0.62, 0.42 + (diag - 3) * 0.035))
        outer = _wobbly(ctrl, N, WOBBLE, rnd, self.sharp)
        ns = _normals(outer)
        inner = _offset(outer, ns, [-outline * (1 + 0.55 * v) for v in _noise(rnd, N, 2, 6)])
        cid = ctx.uid()
        ctx.defs.append(f'<clipPath id="{cid}"><path d="{_path(inner, step=2)}"/></clipPath>')
        out = [f'<path fill="{self.t.line}" d="{_path(outer, step=2)}"/>']
        g = [f'<path fill="{self.t.shade if self.shadow else self.t.fill}" d="{_path(inner, step=2)}"/>']
        if self.shadow:
            ins = _normals(inner)
            sn = _noise(rnd, N, 2, 8)
            facing = [max(0.0, -(nx * LIGHT[0] + ny * LIGHT[1])) for nx, ny in ins]
            core = _offset(inner, ins, [-(self.shadow * f ** 1.3 * (1 + 0.5 * v)) for f, v in zip(facing, sn)])
            g.append(f'<path fill="{self.t.fill}" d="{_path(core, step=2)}"/>')
        g += self._texture(inner, rnd)
        for child, cseed in self.children:
            g.append(child.render(ctx, random.Random(cseed)))
        g += self._highlights(inner, rnd)
        out.append(f'<g clip-path="url(#{cid})">' + "".join(g) + "</g>")
        return "".join(out)

    def _texture(self, inner, rnd):
        if not self.texture:
            return []
        xs, ys = [p[0] for p in inner], [p[1] for p in inner]
        out, tries = [], 0
        while len(out) < self.texture and tries < 400:
            tries += 1
            c = (rnd.uniform(min(xs), max(xs)), rnd.uniform(min(ys), max(ys)))
            if not _inside(c, inner):
                continue
            r = rnd.uniform(0.25, 0.7)
            ctrl = [(c[0] + r * rnd.uniform(0.6, 1.3) * math.cos(a), c[1] + r * rnd.uniform(0.6, 1.3) * math.sin(a))
                    for a in [i * math.pi / 3 for i in range(6)]]
            col = rnd.choice([self.t.shade, self.t.light])
            out.append(f'<path fill="{col}" opacity=".7" d="{_path(_resample(_catmull(ctrl), 24))}"/>')
        return out

    def _highlights(self, inner, rnd):
        if not self.highlights:
            return []
        ns = _normals(inner)
        N = len(inner)
        face = [nx * LIGHT[0] + ny * LIGHT[1] for nx, ny in ns]
        best, cur = [], []
        for i in list(range(N)) * 2:
            if face[i] > 0.55:
                cur.append(i)
                if len(best) < len(cur) <= N:
                    best = list(cur)
            else:
                cur = []
        L = len(best)
        if L < 6:
            return []
        runs = max(1, min(self.highlights, L // 5))
        cuts = sorted(rnd.sample(range(int(L * 0.25), int(L * 0.75)), runs - 1)) if runs > 1 else []
        bounds = [int(L * 0.12)] + cuts + [int(L * 0.9)]
        out = []
        for a, b in zip(bounds, bounds[1:]):
            idx = best[a:max(a + 3, b - 2)]
            pts = _offset([inner[i] for i in idx], [ns[i] for i in idx], [-(0.55 + 0.15 * rnd.random())] * len(idx))
            out.append(_Line.ribbon_svg(pts, self.t.light, 0.42, "brush", None, smooth=False))
        return out


class _Line:
    def __init__(self, pts, color, width, taper, opacity):
        self.pts, self.color, self.width, self.taper, self.opacity = [tuple(p) for p in pts], color, width, taper, opacity

    def bbox_points(self):
        r = self.width / 2
        return [(x + dx, y + dy) for x, y in self.pts for dx, dy in ((r, r), (-r, -r))]

    def render(self, ctx, rnd):
        return self.ribbon_svg([ctx.T(p) for p in self.pts], self.color, self.width, self.taper, self.opacity, rnd=rnd)

    @staticmethod
    def ribbon_svg(pts, color, width, taper, opacity, smooth=True, rnd=None):
        if smooth and len(pts) > 1:
            pts = _resample(_catmull(pts, closed=False), max(16, len(pts) * 10), closed=False)
        n = len(pts)
        jit = (rnd or random.Random(1)).uniform(0, 6)
        widths = []
        for i in range(n):
            t = i / max(1, n - 1)
            wob = 1 + 0.18 * math.sin(7 * t + jit)
            if taper == "brush":  # quick start, long thin tail
                f = min(1, t / 0.15 if t < 0.15 else 1, (1 - t) / 0.35 if t > 0.65 else 1)
                widths.append(width * (0.25 + 0.75 * math.sin(f * math.pi / 2)) * wob)
            else:
                widths.append(width * (1 + 0.08 * math.sin(5 * t + jit)))
        poly = _ribbon(pts, widths, "round" if taper == "round" else None)
        op = f' opacity="{opacity}"' if opacity is not None else ""
        return f'<path fill="{color}"{op} d="{_path(poly)}"/>'


class _Limb:
    def __init__(self, pts, t, width):
        self.pts, self.t, self.width = [tuple(p) for p in pts], t, width
        self.outline = min(LIMB_OUTLINE, width * 0.3)

    def bbox_points(self):
        return _Line(self.pts, "", self.width, "round", None).bbox_points()

    def render(self, ctx, rnd):
        pts = [ctx.T(p) for p in self.pts]
        a = _Line.ribbon_svg(pts, self.t.line, self.width, "round", None, rnd=rnd)
        b = _Line.ribbon_svg(pts, self.t.fill, max(0.15, self.width - 2 * self.outline), "round", None, rnd=rnd)
        return a + b


class _Spot:
    def __init__(self, x, y, rx, ry, color, angle, opacity, wobble=SPOT_WOBBLE):
        self.c, self.rx, self.ry, self.color = (x, y), rx, ry, color
        self.angle, self.opacity, self.wobble = angle, opacity, wobble

    def _ctrl(self, center, scale, tilt):
        pts = []
        for i in range(7):
            a = i * 2 * math.pi / 7 + 0.3
            p = _rotate((self.rx * scale * math.cos(a), self.ry * scale * math.sin(a)), self.angle + tilt)
            pts.append((center[0] + p[0], center[1] + p[1]))
        return pts

    def bbox_points(self):
        return self._ctrl(self.c, 1, 0)

    def render(self, ctx, rnd):
        pts = _wobbly(self._ctrl(ctx.T(self.c), ctx.scale, ctx.tilt), 40, self.wobble, rnd)
        op = f' opacity="{self.opacity}"' if self.opacity is not None else ""
        return f'<path fill="{self.color}"{op} d="{_path(pts)}"/>'


class _Eye:
    def __init__(self, x, y, r, color):
        self.c, self.r, self.color = (x, y), r, color

    def bbox_points(self):
        return [(self.c[0] - self.r, self.c[1] - self.r), (self.c[0] + self.r, self.c[1] + self.r)]

    def render(self, ctx, rnd):
        x, y = ctx.T(self.c)
        r = self.r * ctx.scale
        ball = _Spot(x, y, r, r * 1.08, self.color, 0, None, 0.05)
        glint = _Spot(x - 0.36 * r, y - 0.4 * r, 0.27 * r, 0.27 * r, WHITE, 0, None, 0.01)
        flat = _Ctx(ctx.s, lambda p: p, 1, 0)
        return ball.render(flat, rnd) + glint.render(flat, rnd)


# ------------------------------------------------------------------------- sticker

class Sticker:
    """Collects parts in back-to-front order and writes one SVG.

    name    -- used to prefix every id, so many stickers can share one page.
    tilt    -- degrees; a few degrees off upright makes the sticker feel alive.
    seed    -- change it to get a different but equally hand-drawn wobble.
    """

    def __init__(self, name, tilt=0, seed=1):
        self.name = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "sticker"
        if not -15 <= tilt <= 15:
            raise ValueError("tilt must be between -15 and 15 degrees")
        self.tilt, self.seed = tilt, seed
        self.items = []
        self._n = 0
        self._uid = 0

    def _add(self, item, on):
        self._n += 1
        seed = self.seed * 10007 + self._n * 7919
        (on.children if on is not None else self.items).append((item, seed))
        return item

    # -- drawing API ---------------------------------------------------------
    def part(self, points, t, shadow=1.1, highlights=2, texture=0, sharp=(), on=None):
        """Closed shape through `points` (6-24 points, either winding).

        t          -- a Tones family from tones("name").
        shadow     -- depth of the rim shadow, 0 to 1.6.
        highlights -- broken highlight dashes on the lit edge, 0 to 3.
        texture    -- mottles for naturally uneven surfaces, 0 to 8.
        sharp      -- indices of points that stay pointed: leaf tips, notches,
                      beaks, star points, the bottom of a heart.
        on         -- a part to paint this one onto (clipped to it).
        """
        _need_tones(t)
        return self._add(Part(points, t, _clamp(shadow, 0, 1.6), int(_clamp(highlights, 0, 3)),
                              int(_clamp(texture, 0, 8)), sharp), on)

    def line(self, points, color, width=0.4, taper="brush", opacity=None, on=None):
        """Open brush stroke through `points`. taper: 'brush' (tapered) or 'round'."""
        if taper not in ("brush", "round"):
            raise ValueError("taper must be 'brush' or 'round'")
        return self._add(_Line(points, _check_color(color), width, taper, opacity), on)

    def limb(self, points, t, width=1.2, on=None):
        """Outlined tube (antenna, stalk, tail, thin leg, handle). `width` includes the outline."""
        _need_tones(t)
        return self._add(_Limb(points, t, width), on)

    def spot(self, x, y, rx, ry, color, angle=0, opacity=None, on=None):
        """Loose painted blob: belly patch, spot, seed, antenna knob."""
        return self._add(_Spot(x, y, rx, ry, _check_color(color), angle, opacity), on)

    def eye(self, x, y, r=0.7, on=None):
        """Dark dot eye with a small glint toward the light."""
        return self._add(_Eye(x, y, r, EYE), on)

    def blush(self, x, y, rx=1.0, ry=0.6, on=None):
        """Cheek blush, below and outside an eye."""
        return self._add(_Spot(x, y, rx, ry, BLUSH, 0, 0.8, 0.06), on)

    # -- output --------------------------------------------------------------
    def _all(self, items):
        for item, _ in items:
            yield item
            if isinstance(item, Part):
                yield from self._all(item.children)

    def build(self, title=None):
        pts = [_rotate(p, self.tilt) for it in self._all(self.items) for p in it.bbox_points()]
        if not pts:
            raise ValueError("nothing to draw")
        x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
        y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
        bw, bh = max(1e-6, x1 - x0), max(1e-6, y1 - y0)
        L, m = LONG_SIDE, MARGIN
        if bw >= bh:
            W, H = L, max(round(L * 0.5), min(L, round((L - 2 * m) * bh / bw + 2 * m)))
        else:
            H, W = L, max(round(L * 0.5), min(L, round((L - 2 * m) * bw / bh + 2 * m)))
        k = min((W - 2 * m) / bw, (H - 2 * m) / bh)
        ox = (W - bw * k) / 2 - x0 * k
        oy = (H - bh * k) / 2 - y0 * k

        def T(p):
            q = _rotate(p, self.tilt)
            return (q[0] * k + ox, q[1] * k + oy)

        self._uid = 0
        ctx = _Ctx(self, T, k, self.tilt)
        body = [item.render(ctx, random.Random(seed)) for item, seed in self.items]
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"'
                + (' role="img">\n  <title>' + _esc(title) + "</title>" if title else ' aria-hidden="true">'))
        svg = head + f"\n  <!-- make-stickers style {STYLE} -->\n  <defs>" + "".join(ctx.defs) + "</defs>\n  " + "\n  ".join(body) + "\n</svg>\n"
        return svg, (W, H, k)

    def save(self, path, title=None):
        """Write the SVG. Pass a title for a meaningful image, omit it for pure decoration."""
        svg, (W, H, k) = self.build(title)
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w") as f:
            f.write(svg)
        notes = []
        fams = self._families()
        if len(fams) > 3:
            notes.append(f"{len(fams)} color families in the parts; the style usually needs 1-2 plus neutrals")
        if not 0.6 <= k <= 1.6:
            notes.append(f"drawing was scaled by {k:.2f}; draw in a ~24-unit space so feature sizes stay predictable")
        print(f"{path}: {W}x{H}, {len(svg) / 1024:.1f} KB" + "".join(f"\n  note: {n}" for n in notes))
        return path

    def _families(self):
        hues = []
        for it in self._all(self.items):
            if isinstance(it, Part):
                h, l, s = _hls(it.t.fill)
                if s > 0.25 and l < 0.85:  # neutrals and creams do not count
                    if all(min(abs(h - g), 1 - abs(h - g)) > 0.07 for g in hues):
                        hues.append(h)
        return hues


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


def _need_tones(t):
    if not isinstance(t, Tones):
        raise TypeError('pass a color family from tones("name"), e.g. tones("leaf")')


_ALLOWED = _allowed_colors()


def _esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
