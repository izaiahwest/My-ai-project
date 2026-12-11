"""Original desk bear ("Izzy Bear") as a brick-built LEGO model.

Designs the bear as a 3D grid (1 stud wide x 1 brick tall per cell), turns the
grid into real bricks layer by layer, checks every brick connects, and writes:
  projects/lego-bear/izzy_bear.ldr          LDraw file (opens in BrickLink Studio)
  projects/lego-bear/izzy_bear_booklet.pdf  step-by-step building booklet
  projects/lego-bear/bricklink_wanted_list.xml  upload to BrickLink -> Easy Buy
  projects/lego-bear/parts_list.csv
  projects/lego-bear/preview.png
Booklet pages come from tools/lego_booklet.py + tools/lego_render.py.

Run: python3 tools/lego_bear.py
Change the design by editing the SHAPES section and re-running.
"""
import csv
import os
from collections import defaultdict

import numpy as np

OUT = os.path.join(os.path.dirname(__file__), "..", "projects", "lego-bear")

# ---- colors: name -> (LDraw code, BrickLink color id, hex) ----
COLORS = {
    "Reddish Brown":     (70, 88, "#82422A"),
    "Tan":               (19, 2, "#E4CD9E"),
    "Black":             (0, 11, "#1B2A34"),
    "White":             (15, 1, "#F4F4F4"),
    "Dark Green":        (288, 80, "#184632"),
    "Yellow":            (14, 3, "#F2CD37"),
    "Red":               (4, 5, "#C91A09"),
    "Dark Bluish Gray":  (72, 85, "#6C6E68"),
}

# ---- bricks: (width, length) -> part number. Length runs along LDraw X. ----
# Only the five most common LEGO bricks, so every piece is easy to order.
BRICKS = {
    (2, 4): "3001", (2, 2): "3003",
    (1, 4): "3010", (1, 2): "3004", (1, 1): "3005",
}
BASEPLATE = ("91405", "Plate 16 x 16", "Dark Bluish Gray")

# ---- grid ----
N = 16                      # 16 x 16 studs (matches the base plate)
STUD, BRICK_H = 8.0, 9.6    # mm
LAYERS = 24


def centers():
    xs = (np.arange(N) - N / 2 + 0.5) * STUD          # left -> right
    ys = (np.arange(N) - N / 2 + 0.5) * STUD          # front (-) -> back (+)
    zs = (np.arange(LAYERS) + 0.5) * BRICK_H          # bottom -> top
    return np.meshgrid(xs, ys, zs, indexing="ij")


def ellipsoid(X, Y, Z, c, r):
    return ((X - c[0]) / r[0]) ** 2 + ((Y - c[1]) / r[1]) ** 2 + ((Z - c[2]) / r[2]) ** 2 <= 1


def layer_of(z_mm):
    return int(z_mm // BRICK_H)


# =============================== SHAPES ===============================
def design():
    X, Y, Z = centers()
    col = np.full(X.shape, None, dtype=object)

    def paint(mask, name):
        col[mask & (col == None)] = name  # noqa: E711  (first painter wins)

    k = Z // BRICK_H  # layer index per cell

    # Face details first (they win), painted on the front surface later.
    # Head: big round head, slightly wider than tall.
    head_c, head_r = (0, 6, 166), (60, 52, 50)
    muzzle = ellipsoid(X, Y, Z, (0, -36, 150), (26, 20, 20))
    ears = (ellipsoid(X, Y, Z, (-44, 8, 206), (15, 11, 17)) |
            ellipsoid(X, Y, Z, (44, 8, 206), (15, 11, 17)))
    head = ellipsoid(X, Y, Z, head_c, head_r)
    paint(muzzle, "Tan")
    paint(ears | head, "Reddish Brown")

    # Torso: varsity jacket, rounded barrel shape, layers 7-12.
    t_lo, t_hi = 7 * BRICK_H, 13 * BRICK_H
    tz = np.clip((Z - (t_lo + t_hi) / 2) / ((t_hi - t_lo) / 2), -1, 1)
    taper = 1 - 0.12 * tz ** 2
    torso = ((((X / (42 * taper)) ** 2 + ((Y - 2) / (32 * taper)) ** 2) <= 1)
             & (Z >= t_lo) & (Z < t_hi))
    paint(torso, "Dark Green")

    # Arms down the sides, fused to the jacket (same green = strong bricks).
    arm = np.zeros(X.shape, bool)
    for sx in (-1, 1):
        ax = sx * (44 + (Z - 8 * BRICK_H) * 0.04)
        arm |= ((((X - ax) / 12) ** 2 + ((Y - 2) / 14) ** 2) <= 1) & (Z >= 8 * BRICK_H) & (Z < 13 * BRICK_H)
        paw = ellipsoid(X, Y, Z, (sx * 46, 0, 7.3 * BRICK_H), (11, 12, 9))
        paint(paw & ~torso, "Reddish Brown")
    paint(arm & (k == 8), "White")   # white cuffs
    paint(arm, "Dark Green")

    # Legs (black pants), layers 3-6.
    legs = np.zeros(X.shape, bool)
    for sx in (-1, 1):
        legs |= ((((X - sx * 18) / 15) ** 2 + ((Y - 2) / 16) ** 2) <= 1) & (Z >= 3 * BRICK_H) & (Z < 7 * BRICK_H)
    # Hips: pants widen at the top so the jacket has something to sit on.
    hips = ((((X / 34) ** 2 + ((Y - 2) / 26) ** 2) <= 1) & (k >= 5) & (k <= 6))
    paint(legs | hips, "Black")

    # High-top sneakers: white sole + upper (layers 0-1), red ankle collar (layer 2).
    for sx in (-1, 1):
        foot = ((((X - sx * 19) / 17) ** 2 + ((Y + 8) / 34) ** 2) <= 1) & (Z < 2 * BRICK_H)
        ankle = ((((X - sx * 18) / 17) ** 2 + ((Y - 2) / 18) ** 2) <= 1) & (k == 2)
        paint(foot, "White")
        paint(ankle, "Red")

    filled = col != None  # noqa: E711

    # ---- front-surface details (front = low y index) ----
    def front_paint(cells, name, region=None):
        for (i, kk) in cells:
            js = np.where(filled[i, :, kk])[0]
            if len(js) and (region is None or col[i, js[0], kk] in region):
                col[i, js[0], kk] = name

    ix = lambda x_mm: int(x_mm // STUD + N / 2)  # noqa: E731
    # Eyes: small round black eyes, 1 stud each.
    front_paint([(ix(-20), 18), (ix(20), 18)], "Black")
    # Nose (2 wide) and a smile.
    front_paint([(ix(-4), 16), (ix(4), 16)], "Black")
    front_paint([(ix(-12), 14), (ix(12), 14), (ix(-4), 13), (ix(4), 13)], "Black", {"Tan"})
    # Inner ears: tan.
    front_paint([(ix(-44), 20), (ix(44), 20), (ix(-44), 21), (ix(44), 21)], "Tan", {"Reddish Brown"})
    # Chest letter "I" on the wearer's left (viewer's right), 3 wide x 3 tall.
    lx = [ix(14), ix(22), ix(30)]
    front_paint([(x, 11) for x in lx] + [(lx[1], 10)] + [(x, 9) for x in lx], "Yellow", {"Dark Green"})
    # White collar ring on top jacket layer where the head doesn't cover.
    for i in range(N):
        for j in range(N):
            if col[i, j, 12] == "Dark Green" and col[i, j, 13] is None and abs(i - N / 2 + 0.5) < 5:
                col[i, j, 12] = "White"
    return col


# ============================ BRICKING ============================
def brickify(col, mode=0):
    """Greedy per layer, per color. Cells with nothing below are handled first
    so their brick reaches over a supported cell when possible."""
    bricks = []  # dict(layer, i, j, w(along i), d(along j), color)
    owner = -np.ones(col.shape, int)
    uf = []

    def find(a):
        while uf[a] != a:
            uf[a] = uf[uf[a]]; a = uf[a]
        return a
    for k in range(LAYERS):
        layer = col[:, :, k]
        below = col[:, :, k - 1] if k > 0 else np.full((N, N), "base", object)
        cells = [(i, j) for i in range(N) for j in range(N) if layer[i, j] is not None]
        unsup = lambda c: below[c] is None  # noqa: E731
        # unsupported first, then scan order alternating per layer for interlock
        def nb(c):
            return sum(1 for (di, dj) in ((1, 0), (-1, 0), (0, 1), (0, -1))
                       if 0 <= c[0] + di < N and 0 <= c[1] + dj < N and layer[c[0] + di, c[1] + dj] == layer[c])
        scan = (lambda c: (c[0], c[1])) if (k + mode) % 2 else (lambda c: (c[1], c[0]))
        if mode >= 2:
            cells.sort(key=lambda c: (not unsup(c), nb(c), scan(c)))
        else:
            cells.sort(key=lambda c: (not unsup(c), scan(c)))
        sizes = sorted(BRICKS, key=lambda s: -s[0] * s[1])
        for (i, j) in cells:
            if owner[i, j, k] >= 0:
                continue
            c = layer[i, j]
            best = None
            for (a, b) in sizes:
                for (w, d) in ((b, a), (a, b)) if k % 2 == 0 else ((a, b), (b, a)):
                    for oi in range(w):
                        for oj in range(d):
                            i0, j0 = i - oi, j - oj
                            if i0 < 0 or j0 < 0 or i0 + w > N or j0 + d > N:
                                continue
                            blk = layer[i0:i0 + w, j0:j0 + d]
                            if not all(x == c for x in blk.flat):
                                continue
                            if (owner[i0:i0 + w, j0:j0 + d, k] >= 0).any():
                                continue
                            sup = any(x is not None for x in below[i0:i0 + w, j0:j0 + d].flat)
                            under = {int(x) for x in owner[i0:i0 + w, j0:j0 + d, k - 1].flat
                                     if x >= 0} if k > 0 else set()
                            groups = {find(x) for x in under}
                            # supported > joins separate sections > interlock > bigger
                            score = (sup, len(groups), min(len(under), 3), w * d)
                            if best is None or score > best[0]:
                                best = (score, i0, j0, w, d)
            _, i0, j0, w, d = best
            n = len(bricks)
            owner[i0:i0 + w, j0:j0 + d, k] = n
            bricks.append(dict(layer=k, i=i0, j=j0, w=w, d=d, color=c))
            uf.append(n)
            if k > 0:
                for x in owner[i0:i0 + w, j0:j0 + d, k - 1].flat:
                    if x >= 0:
                        uf[find(int(x))] = find(n)
    return bricks, owner


def build_order(bricks, owner):
    """Bottom-up. A brick is placed once something it touches below is placed.
    Bricks hanging under an overhang are attached right after the layer above."""
    def touching(b, dk):
        k = b["layer"] + dk
        if k < 0 or k >= LAYERS:
            return set()
        blk = owner[b["i"]:b["i"] + b["w"], b["j"]:b["j"] + b["d"], k]
        return {int(x) for x in blk.flat if x >= 0}

    placed, steps = set(), []
    for k in range(LAYERS):
        main = [n for n, b in enumerate(bricks) if b["layer"] == k and
                (k == 0 or touching(b, -1) & placed)]
        placed |= set(main)
        hang, grew = [], True
        while grew:
            grew = False
            for n, b in enumerate(bricks):
                if n in placed or b["layer"] > k:
                    continue
                if touching(b, +1) & placed or (b["layer"] > 0 and touching(b, -1) & placed):
                    placed.add(n); grew = True
                    (main if b["layer"] == k else hang).append(n)
        steps.append((k, main, sorted(hang, key=lambda n: bricks[n]["layer"])))
    # anything left must connect from above later (layer above placed later)
    left = [n for n in range(len(bricks)) if n not in placed]
    return steps, left


def components(bricks, owner):
    parent = list(range(len(bricks)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for n, b in enumerate(bricks):
        if b["layer"] + 1 < LAYERS:
            for m in owner[b["i"]:b["i"] + b["w"], b["j"]:b["j"] + b["d"], b["layer"] + 1].flat:
                if m >= 0:
                    parent[find(n)] = find(int(m))
    roots = defaultdict(list)
    for n in range(len(bricks)):
        roots[find(n)].append(n)
    return list(roots.values())


def part_of(b):
    w, d = b["w"], b["d"]
    key = (min(w, d), max(w, d))
    return BRICKS[key], key


# ============================ OUTPUTS ============================
def write_ldraw(bricks, steps, path):
    L = ["0 Izzy Bear (original design)", "0 Name: izzy_bear.ldr", "0 Author: generated by tools/lego_bear.py", ""]
    bp = COLORS[BASEPLATE[2]][0]
    L.append(f"1 {bp} 0 0 0 1 0 0 0 1 0 0 0 1 {BASEPLATE[0]}.dat")
    L.append("0 STEP")
    for (k, main, hang) in steps:
        for group in (main, hang):
            if not group:
                continue
            for n in group:
                b = bricks[n]
                part, (a, l) = part_of(b)
                cx = (b["i"] + b["w"] / 2 - N / 2) * 20
                cz = (b["j"] + b["d"] / 2 - N / 2) * 20
                y = -24 * (b["layer"] + 1)
                if b["w"] >= b["d"]:   # long side along X (part's native direction)
                    m = "1 0 0 0 1 0 0 0 1"
                else:
                    m = "0 0 1 0 1 0 -1 0 0"
                L.append(f"1 {COLORS[b['color']][0]} {cx:g} {y:g} {cz:g} {m} {part}.dat")
            L.append("0 STEP")
    open(path, "w").write("\n".join(L) + "\n")


def tally(bricks):
    t = defaultdict(int)
    for b in bricks:
        part, size = part_of(b)
        t[(part, size, b["color"])] += 1
    return t


def write_parts(bricks, csv_path, xml_path):
    t = tally(bricks)
    rows = sorted(t.items(), key=lambda kv: (kv[0][2], -kv[0][1][0] * kv[0][1][1]))
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Part #", "Brick", "Color", "Qty", "BrickLink color id"])
        w.writerow([BASEPLATE[0], BASEPLATE[1], BASEPLATE[2], 1, COLORS[BASEPLATE[2]][1]])
        for (part, (a, l), c), q in rows:
            w.writerow([part, f"Brick {a} x {l}", c, q, COLORS[c][1]])
    items = [f"  <ITEM><ITEMTYPE>P</ITEMTYPE><ITEMID>{BASEPLATE[0]}</ITEMID>"
             f"<COLOR>{COLORS[BASEPLATE[2]][1]}</COLOR><MINQTY>1</MINQTY></ITEM>"]
    for (part, _, c), q in rows:
        items.append(f"  <ITEM><ITEMTYPE>P</ITEMTYPE><ITEMID>{part}</ITEMID>"
                     f"<COLOR>{COLORS[c][1]}</COLOR><MINQTY>{q}</MINQTY></ITEM>")
    open(xml_path, "w").write("<INVENTORY>\n" + "\n".join(items) + "\n</INVENTORY>\n")
    return rows


def main():
    os.makedirs(OUT, exist_ok=True)
    col = design()
    best = None
    for mode in range(4):
        b_, o_ = brickify(col, mode)
        st_, lf_ = build_order(b_, o_)
        bad = (len(components(b_, o_)) - 1, len(lf_), sum(len(h) for _, _, h in st_), len(b_))
        print(f"layout {mode}: {bad}")
        if best is None or bad < best[0]:
            best = (bad, b_, o_, st_, lf_)
    _, bricks, owner, steps, left = best
    comps = components(bricks, owner)
    rows = write_parts(bricks, os.path.join(OUT, "parts_list.csv"),
                       os.path.join(OUT, "bricklink_wanted_list.xml"))
    write_ldraw(bricks, steps, os.path.join(OUT, "izzy_bear.ldr"))
    import lego_booklet
    import lego_render
    bl = [dict(i=b["i"], j=b["j"], k=b["layer"], w=b["w"], d=b["d"], color=b["color"]) for b in bricks]
    colors = {c: v[2] for c, v in COLORS.items()}
    inv = [(BASEPLATE[0], 16, 16, BASEPLATE[2], 1)]
    inv += [(part, l, a, c, q) for (part, (a, l), c), q in rows]
    pages = lego_booklet.build(bl, steps, colors, (N, N, BASEPLATE[2]), "IZZY BEAR",
                               "Build your own desk bear", inv,
                               os.path.join(OUT, "izzy_bear_booklet.pdf"), n=N)
    img, _, _ = lego_render.render(bl, colors, size=(900, 1100), base=(N, N, BASEPLATE[2]))
    lego_booklet.flatten(lego_render.crop(img)).save(os.path.join(OUT, "preview.png"))
    print(f"booklet pages: {pages}")
    hanging = sum(len(h) for _, _, h in steps)
    print(f"bricks: {len(bricks)} (+1 base plate)")
    print(f"connected pieces (should be 1): {len(comps)}  sizes: {sorted(map(len, comps), reverse=True)[:5]}")
    print(f"attach-underneath bricks: {hanging}   never placed (should be 0): {len(left)}")
    for (part, (a, l), c), q in rows:
        print(f"  {q:4d} x {a}x{l} {c}")


if __name__ == "__main__":
    main()
