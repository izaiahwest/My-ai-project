"""Izzy's house as a LEGO model, built from real LDraw parts.

Grid: 1 cell = 1 stud wide x 1 brick tall.  i = left->right (as seen from the
street), j = front->back, k = brick layer (0 = foundation course).
Under everything: two layers of plates (the floor).

Run: python3 tools/house_model.py   -> writes projects/lego-house/house.ldr + checks
"""
import os
from collections import defaultdict

import numpy as np

OUT = os.path.join(os.path.dirname(__file__), "..", "projects", "lego-house")

# name: (LDraw code, BrickLink id, hex for booklet text)
COLORS = {
    "Medium Nougat": (84, 150, "#AA7D55"),     # house brick
    "Tan": (19, 2, "#E4CD9E"),                 # siding
    "Dark Bluish Gray": (72, 85, "#6C6E68"),   # roof shingles
    "Light Bluish Gray": (71, 86, "#A0A5A9"),  # foundation / floor
    "White": (15, 1, "#F4F4F4"),               # trim, windows, door, posts
    "Trans-Clear": (47, 12, "#FCFCFC"),        # glass
    "Reddish Brown": (70, 88, "#82422A"),      # garage door
}
BRICK, SIDING, ROOF, FOUND, WHITE, GLASS, GDOOR = ("Medium Nougat", "Tan", "Dark Bluish Gray",
                                                   "Light Bluish Gray", "White", "Trans-Clear", "Reddish Brown")

PLATE_H, BRICK_H = 8, 24
N_PLATES = 2

# Rectangular parts: (w, d) along (i, j) when unrotated -> part id
BRICKS = {(1, 1): "3005", (1, 2): "3004", (1, 3): "3622", (1, 4): "3010", (1, 6): "3009", (1, 8): "3008",
          (2, 2): "3003", (2, 4): "3001"}
PLATES = {(2, 4): "3020", (2, 6): "3795", (2, 8): "3034", (4, 4): "3031", (4, 6): "3032", (4, 8): "3035",
          (4, 10): "3030", (4, 12): "3029", (6, 6): "3958", (6, 8): "3036", (6, 10): "3033", (6, 12): "3028",
          (8, 8): "41539", (8, 16): "92438", (2, 2): "3022", (1, 4): "3710", (1, 2): "3023", (1, 1): "3024",
          (2, 3): "3021", (1, 6): "3666", (1, 8): "3460", (2, 10): "3832", (2, 12): "2445", (1, 3): "3623",
          (1, 10): "4477"}

ROT = {  # facing direction of a part's local -Z side -> LDraw 3x3 matrix
    (0, -1): (1, 0, 0, 0, 1, 0, 0, 0, 1),
    (0, 1): (-1, 0, 0, 0, 1, 0, 0, 0, -1),
    (-1, 0): (0, 0, 1, 0, 1, 0, -1, 0, 0),
    (1, 0): (0, 0, -1, 0, 1, 0, 1, 0, 0),
}
ALONG_J = (0, 0, 1, 0, 1, 0, -1, 0, 0)   # rotate a part's long (local x) axis onto j


def mat_apply(m, v):
    return (m[0] * v[0] + m[1] * v[1] + m[2] * v[2],
            m[3] * v[0] + m[4] * v[1] + m[5] * v[2],
            m[6] * v[0] + m[7] * v[1] + m[8] * v[2])


def X(i):
    return i * 20 + 10


def Z(j):
    return j * 20 + 10


def top_y(k):
    """LDraw Y of the top of brick layer k (Y is down)."""
    return -(N_PLATES * PLATE_H + BRICK_H * (k + 1))


class Model:
    def __init__(self):
        self.cells = {}          # (i,j,k) -> piece index   (brick layers only)
        self.pieces = []         # dicts
        self.plate_cells = {}    # (i,j,p) -> piece index

    def add(self, part, color, pos, rot, cells, layer, kind, plate=False, studs=None, top=None):
        n = len(self.pieces)
        for c in cells:
            tgt = self.plate_cells if plate else self.cells
            if c in tgt:
                raise ValueError(f"overlap at {c}: {part} vs {self.pieces[tgt[c]]['part']}")
            tgt[c] = n
        # studs: cells whose top has studs (others are sloped / smooth)
        self.pieces.append(dict(part=part, color=color, pos=pos, rot=rot, cells=list(cells), layer=layer,
                                kind=kind, plate=plate, studs=set(cells if studs is None else studs)))
        return n


# ----------------------------------------------------------------- house plan
FIRST, SECOND = range(1, 7), range(7, 13)
E1, E2 = 7, 13     # roof eave layers (1-story parts, 2-story parts)


def plan():
    """Returns wall material per cell and the list of openings."""
    mat = {}

    def wall(cells_ij, layers, m):
        for (i, j) in cells_ij:
            for k in layers:
                mat[(i, j, k)] = m

    line_i = lambda j, a, b: [(i, j) for i in range(a, b + 1)]  # noqa: E731
    line_j = lambda i, a, b: [(i, j) for j in range(a, b + 1)]  # noqa: E731

    # Two-story house. Left wing (x0-9) comes forward to the street; middle is set back (j=4).
    wall(line_i(0, 0, 9), range(1, 13), BRICK)            # wing front
    wall(line_j(0, 0, 3), range(1, 13), BRICK)            # wing left side
    wall(line_j(9, 0, 3), range(1, 13), BRICK)            # wing right side (faces porch)
    wall(line_i(4, 10, 21), FIRST, BRICK)                 # middle front, 1st floor (door)
    wall(line_i(4, 10, 21), SECOND, SIDING)               # middle front, 2nd floor
    wall(line_j(0, 4, 19), range(1, 13), SIDING)          # left side
    wall(line_i(19, 1, 20), range(1, 13), SIDING)         # back
    wall(line_j(21, 4, 19), range(1, 13), SIDING)         # right side
    wall([(9, 4)], range(1, 13), BRICK)                   # inside corner, wing meets porch wall
    # Garage (one story, x22-31, j0-11)
    wall(line_i(0, 22, 31), FIRST, BRICK)
    wall(line_j(22, 1, 11), FIRST, BRICK)
    wall(line_j(31, 1, 11), FIRST, BRICK)
    wall(line_i(11, 23, 30), FIRST, BRICK)
    for i in range(23, 31):                               # garage door (brown, flush)
        for k in range(1, 6):
            mat[(i, 0, k)] = GDOOR
    # Porch: beam across the top of the 1st floor ties wing to garage.
    wall(line_i(0, 10, 21), [6], BRICK)
    # Foundation course (concrete) under every wall + porch slab.
    for (i, j, k) in list(mat):
        if k == 1:
            mat[(i, j, 0)] = FOUND
    for i in range(10, 22):
        for j in range(0, 4):
            mat[(i, j, 0)] = FOUND

    # Openings: (part, glass, face, i or j start, fixed coord, bottom layer)
    W23, W22, DOOR = ("60593", "60602", 2, 3), ("60592", "60601", 2, 2), ("60596", "60616a", 4, 6)
    openings = []

    def win(kind, face, a, fixed, kb):
        openings.append((kind, face, a, fixed, kb))

    # Front (street side, face -j)
    win(W23, (0, -1), 3, 0, 2); win(W23, (0, -1), 5, 0, 2)       # wing double window
    win(W23, (0, -1), 4, 0, 9)                                    # wing upstairs
    win(DOOR, (0, -1), 11, 4, 1)                                  # front door
    win(W22, (0, -1), 17, 4, 3)                                   # small window right of door
    win(W23, (0, -1), 12, 4, 9); win(W23, (0, -1), 17, 4, 9)     # upstairs middle
    # Back (face +j)
    for a in (3, 10, 17):
        win(W23, (0, 1), a, 19, 9)
    win(DOOR, (0, 1), 3, 19, 1)                                   # back door to deck
    win(W23, (0, 1), 9, 19, 2); win(W23, (0, 1), 11, 19, 2)      # bay window
    win(W22, (0, 1), 14, 19, 3)
    win(W23, (0, 1), 17, 19, 2)
    # Sides
    win(W23, (-1, 0), 8, 0, 9); win(W23, (-1, 0), 12, 0, 2)
    win(W23, (1, 0), 14, 21, 9)
    win(W22, (1, 0), 5, 31, 3)
    posts = [(10, 0), (15, 0)]
    return mat, openings, posts


ROOF_REGIONS = [
    # (name, i0, i1, j0, j1, eave layer, eave dirs, plateau cap)
    ("main", 0, 21, 4, 19, E2, {(0, -1), (0, 1)}, None),
    ("wing", 0, 9, 0, 11, E2, {(-1, 0), (1, 0)}, None),
    ("upper gable", 15, 20, 4, 9, E2, {(-1, 0), (1, 0)}, None),
    ("garage", 22, 31, 0, 11, E1, {(0, -1), (0, 1), (1, 0)}, None),
    ("porch", 16, 21, 0, 3, E1, {(0, -1)}, 2),
    ("porch gable", 10, 15, 0, 3, E1, {(-1, 0), (1, 0)}, None),
]


def region_c(r, i, j):
    name, i0, i1, j0, j1, E, eaves, cap = r
    dist = {}
    for d in eaves:
        dist[d] = {(-1, 0): i - i0, (1, 0): i1 - i, (0, -1): j - j0, (0, 1): j1 - j}[d]
    c = min(dist.values())
    capped = cap is not None and c > cap
    if capped:
        c = cap
    return c, ({d for d, v in dist.items() if v == c} if not capped else set()), capped


def roof_field():
    h, owner = {}, {}
    for r in ROOF_REGIONS:
        name, i0, i1, j0, j1, E, eaves, cap = r
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                c, _, _ = region_c(r, i, j)
                v = E + c
                if (i, j) not in h or v >= h[(i, j)]:
                    h[(i, j)], owner[(i, j)] = v, r
    return h, owner


DIRS4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def roof_roles(h, owner):
    roles = {}
    for (i, j), v in h.items():
        r = owner[(i, j)]
        c, dirs, capped = region_c(r, i, j)
        if capped:
            roles[(i, j, v)] = ("T", None)
            continue
        roles[(i, j, v)] = ("S", frozenset(dirs))
        if v - 1 >= r[5]:
            roles[(i, j, v - 1)] = ("F", None)
    return roles


# Roof part templates in the part's own frame: list of ((x, z) cell centre LDU, role)
# role: ("S", dirs) sloped top facing dirs | ("F",) flat with studs | ("V", (dx,dz)) valley corner
def _row(xs, z, role):
    return [((x, z), role) for x in xs]


TEMPLATES = [
    ("3037", _row((-30, -10, 10, 30), -20, ("S", {(0, -1)})) + _row((-30, -10, 10, 30), 0, ("F",))),
    ("3038", _row((-20, 0, 20), -20, ("S", {(0, -1)})) + _row((-20, 0, 20), 0, ("F",))),
    ("3039", _row((-10, 10), -20, ("S", {(0, -1)})) + _row((-10, 10), 0, ("F",))),
    ("3040b", _row((0,), -20, ("S", {(0, -1)})) + _row((0,), 0, ("F",))),
    ("3043", _row((-10, 10), -10, ("S", {(0, -1)})) + _row((-10, 10), 10, ("S", {(0, 1)}))),
    ("3044b", _row((0,), -10, ("S", {(0, -1)})) + _row((0,), 10, ("S", {(0, 1)}))),
    ("3045", [((0, 0), ("F",)), ((0, -20), ("S", {(0, -1)})), ((20, 0), ("S", {(1, 0)})),
              ((20, -20), ("S", {(0, -1), (1, 0)}))]),
    ("3048b", [((-10, 0), ("S", {(0, -1), (-1, 0)})), ((10, 0), ("S", {(0, -1), (1, 0)}))]),
]


def rot2(m, v):
    """rotate an (x, z) vector with an LDraw matrix (about Y)."""
    x, _, z = mat_apply(m, (v[0], 0, v[1]))
    return (round(x), round(z))


def place_roof(model, roles):
    todo = set(roles)
    unmatched = []
    def prio(c):
        r = roles[c]
        multi = r[0] == "S" and len(r[1]) > 1
        return (c[2], not multi, c[1], c[0])
    order = sorted(todo, key=prio)
    for cell in order:
        if cell not in todo:
            continue
        best = None
        for part, tmpl in TEMPLATES:
            for face, m in ROT.items():
                rt = []
                for (xz, role) in tmpl:
                    w = rot2(m, xz)
                    if role[0] == "S":
                        rr = ("S", frozenset(rot2(m, d) for d in role[1]))
                    elif role[0] == "V":
                        dx, dz = rot2(m, role[1])
                        rr = ("V", ((dx, 0), (0, dz)))
                    else:
                        rr = ("F", None)
                    rt.append((w, rr))
                # anchor each template cell on `cell`
                for (w0, r0) in rt:
                    ox, oz = X(cell[0]) - w0[0], Z(cell[1]) - w0[1]
                    cells = []
                    ok = True
                    for (w, rr) in rt:
                        ci, cj = (ox + w[0] - 10) / 20, (oz + w[1] - 10) / 20
                        if ci != int(ci) or cj != int(cj):
                            ok = False; break
                        c = (int(ci), int(cj), cell[2])
                        want = roles.get(c)
                        if c not in todo or want is None:
                            ok = False; break
                        if rr[0] == "F" and want[0] not in ("F", "T"):
                            ok = False; break
                        if rr[0] == "S" and (want[0] != "S" or want[1] != rr[1]):
                            ok = False; break
                        if rr[0] == "V" and (want[0] != "V" or set(want[1]) != set(rr[1])):
                            ok = False; break
                        cells.append((c, rr))
                    if ok:
                        score = len(cells)
                        if best is None or score > best[0]:
                            best = (score, part, m, (ox, oz), cells)
        if best is None:
            unmatched.append((cell, roles[cell]))
            todo.discard(cell)
            continue
        _, part, m, (ox, oz), cells = best
        for c, _ in cells:
            todo.discard(c)
        studs = [c for c, rr in cells if rr[0] == "F"]
        model.add(part, ROOF, (ox, top_y(cell[2]), oz), m, [c for c, _ in cells], cell[2], "roof", studs=studs)
    return unmatched


def brick_layer(model, cells_by_color, k, sizes=BRICKS):
    """Greedy bricking of one layer with interlock preference."""
    below = {}
    for c, n in model.cells.items():
        if c[2] == k - 1:
            below[(c[0], c[1])] = n
    for color, cells in cells_by_color.items():
        free = set(cells)
        # walls are 1 wide: process ends/corners first
        def nbc(c):
            return sum((c[0] + d[0], c[1] + d[1]) in free for d in DIRS4)
        for c in sorted(cells, key=lambda c: (nbc(c), c[0], c[1]) if k % 2 else (nbc(c), c[1], c[0])):
            if c not in free:
                continue
            best = None
            for (w, d), part in sizes.items():
                for (ww, dd) in ((w, d), (d, w)):
                    for oi in range(ww):
                        for oj in range(dd):
                            i0, j0 = c[0] - oi, c[1] - oj
                            fp = [(i0 + a, j0 + b) for a in range(ww) for b in range(dd)]
                            if not all(p in free for p in fp):
                                continue
                            under = {below[p] for p in fp if p in below}
                            score = (len(under) > 0, min(len(under), 3), ww * dd)
                            if best is None or score > best[0]:
                                best = (score, part, i0, j0, ww, dd, fp)
            _, part, i0, j0, ww, dd, fp = best
            for p in fp:
                free.discard(p)
            cx, cz = (X(i0) + X(i0 + ww - 1)) / 2, (Z(j0) + Z(j0 + dd - 1)) / 2
            rot = ROT[(0, -1)] if ww >= dd else ALONG_J
            model.add(part, color, (cx, top_y(k), cz), rot, [(p[0], p[1], k) for p in fp], k, "brick")


def plates(model, footprint):
    """Two staggered plate layers under the whole footprint."""
    for p in range(N_PLATES):
        free = set(footprint)
        below = {(c[0], c[1]): n for c, n in model.plate_cells.items() if c[2] == p - 1}
        for c in sorted(footprint, key=lambda c: (c[1], c[0]) if p == 0 else (c[0], c[1])):
            if c not in free:
                continue
            best = None
            for (w, d), part in PLATES.items():
                for (ww, dd) in ((w, d), (d, w)):
                    i0, j0 = c
                    fp = [(i0 + a, j0 + b) for a in range(ww) for b in range(dd)]
                    if not all(q in free for q in fp):
                        continue
                    under = {below[q] for q in fp if q in below}
                    score = (min(len(under), 4), ww * dd) if p else (ww * dd,)
                    if best is None or score > best[0]:
                        best = (score, part, ww, dd, fp)
            _, part, ww, dd, fp = best
            for q in fp:
                free.discard(q)
            cx, cz = (X(c[0]) + X(c[0] + ww - 1)) / 2, (Z(c[1]) + Z(c[1] + dd - 1)) / 2
            rot = ROT[(0, -1)] if ww >= dd else ALONG_J
            model.add(part, FOUND, (cx, -PLATE_H * (p + 1), cz), rot, [(q[0], q[1], p) for q in fp], p,
                      "plate", plate=True)


def build():
    m = Model()
    mat, openings, posts = plan()
    footprint = {(i, j) for (i, j, k) in mat}
    for i in range(0, 32):
        for j in range(0, 20):
            if (i <= 21 and j <= 19) or (i >= 22 and j <= 11):
                footprint.add((i, j))
    plates(m, sorted(footprint))

    # windows / doors first (they carve their cells out of the walls)
    for (part, glass, w, hgt), face, a, fixed, kb in openings:
        if face[1] != 0:        # wall runs along i
            cells_ij = [(a + t, fixed) for t in range(w)]
        else:
            cells_ij = [(fixed, a + t) for t in range(w)]
        cells = [(i, j, k) for (i, j) in cells_ij for k in range(kb, kb + hgt)]
        for c in cells:
            mat.pop(c, None)
        cx = sum(X(c[0]) for c in cells_ij) / w
        cz = sum(Z(c[1]) for c in cells_ij) / w
        y = top_y(kb + hgt - 1)
        rot = ROT[face]
        top = [(i, j, kb + hgt - 1) for (i, j) in cells_ij]
        n = m.add(part, WHITE, (cx, y, cz), rot, cells, kb, "opening", studs=top)
        if part == "60596":
            off = mat_apply(rot, (-32, 0, 5))
            m.pieces.append(dict(part=glass, color=WHITE, pos=(cx + off[0], y + off[1], cz + off[2]), rot=rot,
                                 cells=[], layer=kb, kind="insert", plate=False, studs=set(), parent=n))
        else:
            m.pieces.append(dict(part=glass, color=GLASS, pos=(cx, y, cz), rot=rot, cells=[], layer=kb,
                                 kind="insert", plate=False, studs=set(), parent=n))
    # porch posts: stacked round 1x1 bricks
    for (i, j) in posts:
        for k in range(1, 6):
            m.add("3062b", WHITE, (X(i), top_y(k), Z(j)), ROT[(0, -1)], [(i, j, k)], k, "post")

    # roof
    h, owner = roof_field()
    roles = roof_roles(h, owner)
    # gable-end walls: fill wall columns from the eave up to just under the roof
    for (i, j, k), mm in list(mat.items()):
        pass
    wall_tops = defaultdict(int)
    wall_mat = {}
    for (i, j, k), mm in mat.items():
        if k > 0 and k >= wall_tops[(i, j)]:
            wall_tops[(i, j)] = k
            wall_mat[(i, j)] = mm
    gable_mat = {}
    for (i, j), top in wall_tops.items():
        if (i, j) not in h:
            continue
        roof_low = min(k for (a, b, k) in roles if (a, b) == (i, j))
        for k in range(top + 1, roof_low):
            gable_mat[(i, j, k)] = SIDING if wall_mat[(i, j)] == SIDING else (
                WHITE if j == 0 and 10 <= i <= 15 else wall_mat[(i, j)])
    mat.update(gable_mat)

    # walls + gables, layer by layer
    top_k = max(k for (_, _, k) in mat)
    for k in range(0, top_k + 1):
        by = defaultdict(list)
        for (i, j, kk), mm in mat.items():
            if kk == k and (i, j, k) not in m.cells:
                by[mm].append((i, j))
        brick_layer(m, by, k)
    unmatched = place_roof(m, roles)
    # Hidden supports where two roof sections meet: plain dark-gray bricks.
    flat = defaultdict(list)
    slopes_left = []
    for (c, r) in unmatched:
        if r[0] in ("F", "T"):
            flat[c[2]].append((c[0], c[1]))
        else:
            slopes_left.append((c, r))
    for k in sorted(flat):
        brick_layer(m, {ROOF: flat[k]}, k)
    return m, slopes_left, roles


# ----------------------------------------------------------------- checks
def check(m):
    """Every piece must sit on studs (or hang from something placed earlier);
    nothing may sit on a sloped/smooth top; everything must be one connected model."""
    problems = []
    stud_cells = {}
    for n, p in enumerate(m.pieces):
        for c in p["studs"]:
            stud_cells[c] = n
    parent = list(range(len(m.pieces)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a

    def union(a, b):
        parent[find(a)] = find(b)

    top_plate = {(c[0], c[1]): n for c, n in m.plate_cells.items() if c[2] == N_PLATES - 1}
    for n, p in enumerate(m.pieces):
        if p.get("parent") is not None:
            union(n, p["parent"]); continue
        if p["plate"]:
            for c in p["cells"]:
                if c[2] > 0:
                    union(n, m.plate_cells[(c[0], c[1], c[2] - 1)]) if (c[0], c[1], c[2] - 1) in m.plate_cells else None
            continue
        below_ok = False
        for (i, j, k) in p["cells"]:
            if k == p["layer"]:
                if k == 0:
                    if (i, j) in top_plate:
                        below_ok = True; union(n, top_plate[(i, j)])
                else:
                    q = m.cells.get((i, j, k - 1))
                    if q is not None and q != n:
                        if (i, j, k - 1) in stud_cells:
                            below_ok = True; union(n, q)
                        else:
                            problems.append(f"{p['part']} at {(i, j, k)} sits on a smooth/sloped top of {m.pieces[q]['part']}")
        # anything above?
        for c in p["cells"]:
            q = m.cells.get((c[0], c[1], c[2] + 1))
            if q is not None and q != n and c in p["studs"]:
                union(n, q)
        if not below_ok and p["kind"] == "brick" and p["color"] == ROOF:
            # valley support: must clip under a roof piece directly above it
            above = {m.cells.get((c[0], c[1], c[2] + 1)) for c in p["cells"]} - {None}
            if above:
                p["hang_parent"] = min(above)
                union(n, p["hang_parent"])
                continue
        if not below_ok and p["kind"] != "roof":
            problems.append(f"{p['part']} {p['color']} at layer {p['layer']} cells {p['cells'][:2]} has nothing under it")
        if not below_ok and p["kind"] == "roof":
            problems.append(f"roof {p['part']} at {p['cells'][:2]} not resting on studs")
    roots = {find(n) for n in range(len(m.pieces))}
    return problems, len(roots)


def write_ldr(m, path, steps=None):
    lines = ["0 Izzy's House", "0 Name: house.ldr", "0 Author: tools/house_model.py", ""]
    order = steps if steps else [list(range(len(m.pieces)))]
    for st in order:
        for n in st:
            p = m.pieces[n]
            x, y, z = p["pos"]
            lines.append(f"1 {COLORS[p['color']][0]} {x:g} {y:g} {z:g} " + " ".join(f"{v:g}" for v in p["rot"])
                         + f" {p['part']}.dat")
        lines.append("0 STEP")
    open(path, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    m, unmatched, roles = build()
    probs, comps = check(m)
    print("pieces:", len(m.pieces))
    print("unmatched roof cells:", len(unmatched))
    for u in unmatched[:40]:
        print("  ", u)
    print("problems:", len(probs))
    for p in probs[:40]:
        print("  ", p)
    print("connected groups:", comps)
    write_ldr(m, os.path.join(OUT, "house.ldr"))
