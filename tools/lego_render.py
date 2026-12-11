"""Instruction-booklet style 3D renderer for brick models (no external deps but Pillow/numpy).

Bricks are axis-aligned boxes on a stud grid. Rendering is orthographic with
painter's ordering over unit cells (exact for a regular grid), studs on exposed
tops, brick outlines only along brick boundaries.
"""
import math
from PIL import Image, ImageDraw

LAYER_H = 1.2          # brick height in stud units (9.6 mm / 8 mm)
STUD_R, STUD_H = 0.30, 0.21
PLATE_H = 0.4


def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def shade(rgb, f):
    if f >= 1:
        return tuple(int(c + (255 - c) * (f - 1)) for c in rgb)
    return tuple(int(c * f) for c in rgb)


class Camera:
    def __init__(self, azim=-35, elev=32):
        self.a, self.e = math.radians(azim), math.radians(elev)
        self.ca, self.sa = math.cos(self.a), math.sin(self.a)
        self.ce, self.se = math.cos(self.e), math.sin(self.e)

    def rot(self, x, y, z):
        return x * self.ca - y * self.sa, x * self.sa + y * self.ca, z

    def proj(self, x, y, z):
        rx, ry, rz = self.rot(x, y, z)
        return rx, rz * self.ce + ry * self.se          # screen (u right, v up)

    def depth(self, x, y, z):
        rx, ry, rz = self.rot(x, y, z)
        return ry * self.ce - rz * self.se              # bigger = farther

    def faces_visible(self):
        out = []
        for n in ((0, 0, 1), (0, 0, -1), (0, -1, 0), (0, 1, 0), (1, 0, 0), (-1, 0, 0)):
            if self.depth(*n) < -1e-6:
                out.append(n)
        return out


FACE_LIGHT = {(0, 0, 1): 1.18, (0, 0, -1): 0.55, (0, -1, 0): 1.0, (0, 1, 0): 0.8, (1, 0, 0): 0.78, (-1, 0, 0): 0.9}


def render(bricks, colors, cam=None, size=(1400, 1400), base=None, highlight=(), arrows=(),
           scale=None, center=None, bg=(255, 255, 255, 0), ss=2):
    """bricks: list of dict(i,j,k,w,d,color). base: (w,d,color) plate under layer 0.
    Returns RGBA image. highlight: brick indexes to outline in red. arrows: brick indexes
    that get an 'attach from below' arrow."""
    cam = cam or Camera()
    cell = {}
    for n, b in enumerate(bricks):
        for i in range(b["i"], b["i"] + b["w"]):
            for j in range(b["j"], b["j"] + b["d"]):
                cell[(i, j, b["k"])] = n
    # bounds -> transform
    pts = []
    for (i, j, k) in cell:
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    pts.append(cam.proj(i + dx, j + dy, (k + dz) * LAYER_H))
    if base:
        for x in (0, base[0]):
            for y in (0, base[1]):
                for z in (-PLATE_H, 0):
                    pts.append(cam.proj(x, y, z))
    W, H = size[0] * ss, size[1] * ss
    us, vs = [p[0] for p in pts] or [0], [p[1] for p in pts] or [0]
    if scale is None:
        scale = 0.9 * min(size[0] / (max(us) - min(us) + 1e-6), size[1] / (max(vs) - min(vs) + 1e-6))
    if center is None:
        center = ((max(us) + min(us)) / 2, (max(vs) + min(vs)) / 2)
    S = scale * ss

    def P(x, y, z):
        u, v = cam.proj(x, y, z)
        return (W / 2 + (u - center[0]) * S, H / 2 - (v - center[1]) * S)

    img = Image.new("RGBA", (W, H), bg)
    dr = ImageDraw.Draw(img)
    lw = max(1, int(S * 0.035))
    vis = cam.faces_visible()

    items = []  # (depth, kind, payload)
    if base:
        bw, bd, bcol = base
        for i in range(bw):
            for j in range(bd):
                items.append((cam.depth(i + .5, j + .5, -PLATE_H / 2), "plate", (i, j)))
    for (i, j, k), n in cell.items():
        items.append((cam.depth(i + .5, j + .5, (k + .5) * LAYER_H), "cell", (i, j, k, n)))
    items.sort(key=lambda t: -t[0])

    def outline_col(rgb):
        return (90, 90, 90) if sum(rgb) < 200 else shade(rgb, 0.45)

    def draw_box_faces(x0, y0, z0, x1, y1, z1, rgb, nb_same, top_studs):
        for n in vis:
            if nb_same(n) == "solid":
                continue
            if n == (0, 0, 1):
                q = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
            elif n == (0, 0, -1):
                q = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
            elif n == (0, -1, 0):
                q = [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]
            elif n == (0, 1, 0):
                q = [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]
            elif n == (1, 0, 0):
                q = [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]
            else:
                q = [(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)]
            poly = [P(*p) for p in q]
            dr.polygon(poly, fill=shade(rgb, FACE_LIGHT[n]))
            # edges: draw only where this face meets a different brick / outside
            for e in range(4):
                a, b = q[e], q[(e + 1) % 4]
                mid = tuple((a[t] + b[t]) / 2 for t in range(3))
                if nb_same(n, edge_mid=mid) != "inner":
                    dr.line([P(*a), P(*b)], fill=outline_col(rgb), width=lw)
        if top_studs:
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            draw_stud(cx, cy, z1, rgb)

    def draw_stud(cx, cy, z, rgb, r=STUD_R, h=STUD_H):
        N = 24
        bot = [P(cx + r * math.cos(t), cy + r * math.sin(t), z) for t in [2 * math.pi * q / N for q in range(N)]]
        top = [P(cx + r * math.cos(t), cy + r * math.sin(t), z + h) for t in [2 * math.pi * q / N for q in range(N)]]
        # side silhouette: leftmost/rightmost on screen
        li = min(range(N), key=lambda q: bot[q][0]); ri = max(range(N), key=lambda q: bot[q][0])
        side = [bot[li], bot[ri], top[ri], top[li]]
        # lower half of bottom ellipse for nicer silhouette
        lower = sorted(bot, key=lambda p: p[0])
        dr.polygon(side, fill=shade(rgb, 0.85))
        dr.polygon(bot, fill=shade(rgb, 0.85))
        dr.polygon(top, fill=shade(rgb, 1.12), outline=outline_col(rgb), width=max(1, lw - 1))
        dr.line([bot[li], top[li]], fill=outline_col(rgb), width=max(1, lw - 1))
        dr.line([bot[ri], top[ri]], fill=outline_col(rgb), width=max(1, lw - 1))
        # bottom arc (front half)
        arc = [bot[q] for q in range(N) if cam.depth(cx + r * math.cos(2 * math.pi * q / N),
                                                     cy + r * math.sin(2 * math.pi * q / N), z) <=
               cam.depth(cx, cy, z)]
        arc.sort(key=lambda p: p[0])
        if len(arc) > 1:
            dr.line(arc, fill=outline_col(rgb), width=max(1, lw - 1))

    for _, kind, pay in items:
        if kind == "plate":
            i, j = pay
            rgb = _hex(colors[base[2]])

            def nbp(n, edge_mid=None, i=i, j=j):
                if n == (0, 0, 1):
                    if edge_mid is not None:
                        return "edge"
                    return "solid" if (i, j, 0) in cell else "open"
                if n == (0, 0, -1):
                    return "open"
                ni, nj = i + n[0], j + n[1]
                if 0 <= ni < base[0] and 0 <= nj < base[1]:
                    if edge_mid is not None:
                        return "inner" if abs(edge_mid[2] - (-PLATE_H)) > 1e-6 and abs(edge_mid[2]) > 1e-6 else "edge"
                    return "solid"
                return "open"
            # draw plate cell faces; outline only the outer border
            x0, y0, x1, y1 = i, j, i + 1, j + 1
            for n in vis:
                st = nbp(n)
                if st == "solid":
                    continue
                if n == (0, 0, 1):
                    q = [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)]
                elif n == (0, -1, 0):
                    q = [(x0, y0, -PLATE_H), (x1, y0, -PLATE_H), (x1, y0, 0), (x0, y0, 0)]
                elif n == (0, 1, 0):
                    q = [(x0, y1, -PLATE_H), (x1, y1, -PLATE_H), (x1, y1, 0), (x0, y1, 0)]
                elif n == (1, 0, 0):
                    q = [(x1, y0, -PLATE_H), (x1, y1, -PLATE_H), (x1, y1, 0), (x1, y0, 0)]
                elif n == (-1, 0, 0):
                    q = [(x0, y0, -PLATE_H), (x0, y1, -PLATE_H), (x0, y1, 0), (x0, y0, 0)]
                else:
                    continue
                dr.polygon([P(*p) for p in q], fill=shade(rgb, FACE_LIGHT[n]))
                for e in range(4):
                    a, b = q[e], q[(e + 1) % 4]
                    border = False
                    for (ax, ay) in ((a[0], a[1]), (b[0], b[1])):
                        pass
                    # outline plate perimeter edges
                    if n != (0, 0, 1):
                        border = True
                    else:
                        if a[0] == b[0] and a[0] in (0, base[0]):
                            border = True
                        if a[1] == b[1] and a[1] in (0, base[1]):
                            border = True
                    if border:
                        dr.line([P(*a), P(*b)], fill=outline_col(rgb), width=lw)
            if (i, j, 0) not in cell and (0, 0, 1) in vis:
                draw_stud(i + .5, j + .5, 0, rgb)
            continue

        i, j, k, n = pay
        b = bricks[n]
        rgb = _hex(colors[b["color"]])

        def nb(nrm, edge_mid=None, i=i, j=j, k=k, n=n):
            ni, nj, nk = i + nrm[0], j + nrm[1], k + nrm[2]
            if edge_mid is None:
                return "solid" if (ni, nj, nk) in cell else "open"
            # edge is internal if the cell across that edge (in-plane) is the same brick
            ex, ey, ez = edge_mid
            cx, cy, cz = i + .5, j + .5, (k + .5) * LAYER_H
            dx = 0 if abs(ex - cx) < 1e-6 else (1 if ex > cx else -1)
            dy = 0 if abs(ey - cy) < 1e-6 else (1 if ey > cy else -1)
            dz = 0 if abs(ez - cz) < 1e-6 else (1 if ez > cz else -1)
            # remove the face-normal component, keep the in-plane direction
            dx, dy, dz = (dx if nrm[0] == 0 else 0), (dy if nrm[1] == 0 else 0), (dz if nrm[2] == 0 else 0)
            if dz != 0:
                return "edge"                      # top/bottom of a brick is always an edge
            if cell.get((i + dx, j + dy, k)) == n:
                # also internal only if the neighbour face is exposed too (same plane)
                return "inner"
            return "edge"

        top_open = (i, j, k + 1) not in cell
        draw_box_faces(i, j, k * LAYER_H, i + 1, j + 1, (k + 1) * LAYER_H, rgb, nb,
                       top_open and (0, 0, 1) in vis)

    for n in highlight:
        b = bricks[n]
        x0, y0, z0 = b["i"], b["j"], b["k"] * LAYER_H
        x1, y1, z1 = x0 + b["w"], y0 + b["d"], z0 + LAYER_H
        corners = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        sp = [P(*c) for c in corners]
        dr.rectangle([min(p[0] for p in sp) - 4 * ss, min(p[1] for p in sp) - 4 * ss,
                      max(p[0] for p in sp) + 4 * ss, max(p[1] for p in sp) + 4 * ss],
                     outline=(220, 30, 30), width=3 * ss)
    for n in arrows:
        b = bricks[n]
        cx, cy, z0 = b["i"] + b["w"] / 2, b["j"] + b["d"] / 2, b["k"] * LAYER_H
        a0, a1 = P(cx, cy, z0 - 2.2), P(cx, cy, z0 - 0.15)
        dr.line([a0, a1], fill=(220, 30, 30), width=5 * ss)
        hw = 0.35 * S
        dr.polygon([(a1[0], a1[1] - 0.05 * S), (a1[0] - hw / 2, a1[1] + hw), (a1[0] + hw / 2, a1[1] + hw)],
                   fill=(220, 30, 30))
    out = img.resize(size, Image.LANCZOS)
    return out, scale, center


def crop(img, pad=10):
    bb = img.getbbox()
    if not bb:
        return img
    return img.crop((max(0, bb[0] - pad), max(0, bb[1] - pad), min(img.width, bb[2] + pad), min(img.height, bb[3] + pad)))
