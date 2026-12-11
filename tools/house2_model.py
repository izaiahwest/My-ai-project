"""Izzy's house, detailed edition: 1 stud = 1 foot, built from real LEGO parts.

Same house as tools/house_model.py, measured from his July 2024 street photo and the Redfin
photos, at about 1.6x the size, with textured parts:
  - brick walls:   1x2 / 1x4 bricks with masonry profile (98283 / 15533), Medium Nougat
  - siding walls:  1x2 / 1x4 bricks with groove (4216 / 2653), Light Bluish Gray = lap siding
  - white fascia course under every eave, white rake trim on every gable, white windows
  - double-hung windows (two 1x2x2 windows stacked), door with panes, round gable vents,
    porch columns, garage door with a window row, carriage lamps
  - roof in Black: 45 degree slopes on the two-story parts, 33 degree slopes on the garage and porch
    (the pitches in the photos)

Grid: i = left->right from the street (0..55), j = front->back (0..33), k = brick layer.
Two plate layers under everything. Every part/color is checked against Rebrickable
(tools/part_check.py) by tools/house_booklet.py.

Run: python3 tools/house2_model.py   (prints checks, writes projects/lego-house-2/house.ldr)
"""
import os
from collections import defaultdict

OUT = os.path.join(os.path.dirname(__file__), "..", "projects", "lego-house-2")
TITLE = "MY HOUSE"
SUBTITLE = "Detailed edition"
SET_NO = "No. 0002"

# name: (LDraw code, BrickLink color id, hex)
COLORS = {
    "Medium Nougat": (84, 150, "#AA7D55"),
    "Light Bluish Gray": (71, 86, "#A0A5A9"),
    "Black": (0, 11, "#1B2A34"),
    "White": (15, 1, "#F4F4F4"),
    "Trans-Clear": (47, 12, "#FCFCFC"),
    "Trans-Black": (40, 13, "#635F52"),
}
ROOF = "Black"
WHITE, GLASS = "White", "Trans-Clear"

PLATE_H, BRICK_H = 8, 24
N_PLATES = 2

PLAIN = {(1, 1): "3005", (1, 2): "3004", (1, 3): "3622", (1, 4): "3010", (1, 6): "3009", (1, 8): "3008"}
# material -> (color, sizes)
MATS = {
    "brick": ("Medium Nougat", {(1, 1): "3005", (1, 2): "98283", (1, 4): "15533"}),
    "siding": ("Light Bluish Gray", {(1, 1): "3005", (1, 2): "4216", (1, 4): "2653"}),
    "found": ("Light Bluish Gray", PLAIN),
    "inner": ("Light Bluish Gray", PLAIN),
    "white": ("White", {**PLAIN, (1, 10): "6111"}),
    "gdoor": ("White", {(1, 1): "3005", (1, 2): "4216", (1, 4): "2653"}),
    "gwin": ("Trans-Black", {(1, 2): "3065"}),
    "sidelight": ("Trans-Clear", {(1, 1): "3005"}),
    "support": ("Black", PLAIN),
}
PLATES = {(2, 4): "3020", (2, 6): "3795", (2, 8): "3034", (4, 4): "3031", (4, 6): "3032", (4, 8): "3035",
          (4, 10): "3030", (4, 12): "3029", (6, 6): "3958", (6, 8): "3036", (6, 10): "3033", (6, 12): "3028",
          (8, 8): "41539", (8, 16): "92438", (2, 2): "3022", (1, 4): "3710", (1, 2): "3023", (1, 1): "3024",
          (2, 3): "3021", (1, 6): "3666", (1, 8): "3460", (2, 10): "3832", (2, 12): "2445", (1, 3): "3623",
          (1, 10): "4477", (6, 14): "3456", (6, 16): "3027"}

ROT = {
    (0, -1): (1, 0, 0, 0, 1, 0, 0, 0, 1),
    (0, 1): (-1, 0, 0, 0, 1, 0, 0, 0, -1),
    (-1, 0): (0, 0, 1, 0, 1, 0, -1, 0, 0),
    (1, 0): (0, 0, -1, 0, 1, 0, 1, 0, 0),
}
ALONG_J = (0, 0, 1, 0, 1, 0, -1, 0, 0)
BUY_AS = {"3048b": "3048c"}   # LDraw shape -> the version LEGO makes now (same shape)
STEPS_PER_PAGE = 1
STEP_RES = 2200
LINE_WIDTH = 1
HIGHLIGHT = True
MAX_PER_STEP = 12
CENTER = (28, 17)
OUTWARD = (1, 0, 0, 0, 0, -1, 0, 1, 0)   # part's bottom faces the wall (+z), its top faces the street (-z)
DIRS4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]

# camera for the step pictures (LDraw coords)
CAM_TGT = (560, -330, 340)
CAM_POS = (CAM_TGT[0] - 3700, CAM_TGT[1] - 2850, CAM_TGT[2] - 5250)


def mat_apply(m, v):
    return (m[0] * v[0] + m[1] * v[1] + m[2] * v[2],
            m[3] * v[0] + m[4] * v[1] + m[5] * v[2],
            m[6] * v[0] + m[7] * v[1] + m[8] * v[2])


def mat_mul(a, b):
    return tuple(sum(a[r * 3 + t] * b[t * 3 + c] for t in range(3)) for r in range(3) for c in range(3))


def X(i):
    return i * 20 + 10


def Z(j):
    return j * 20 + 10


def top_y(k):
    return -(N_PLATES * PLATE_H + BRICK_H * (k + 1))


class Model:
    def __init__(self):
        self.cells = {}
        self.pieces = []
        self.plate_cells = {}

    def add(self, part, color, pos, rot, cells, layer, kind, plate=False, studs=None, **kw):
        n = len(self.pieces)
        tgt = self.plate_cells if plate else self.cells
        for c in cells:
            if c in tgt:
                raise ValueError(f"overlap at {c}: {part} vs {self.pieces[tgt[c]]['part']}")
            tgt[c] = n
        d = dict(part=part, color=color, pos=pos, rot=rot, cells=list(cells), layer=layer, kind=kind,
                 plate=plate, studs=set(cells if studs is None else studs))
        d.update(kw)
        self.pieces.append(d)
        return n

    def attach(self, part, color, pos, rot, parent, layer):
        self.pieces.append(dict(part=part, color=color, pos=pos, rot=rot, cells=[], layer=layer, kind="insert",
                                plate=False, studs=set(), parent=parent))
        return len(self.pieces) - 1


# ----------------------------------------------------------------- house plan (feet = studs)
E2, E1 = 15, 9          # first roof layer over the two-story walls / over the garage + porch
GROUND, UPPER = range(1, 8), range(8, 15)


def plan():
    mat = {}

    def wall(cells, layers, m):
        for (i, j) in cells:
            for k in layers:
                mat[(i, j, k)] = m

    li = lambda j, a, b: [(i, j) for i in range(a, b + 1)]  # noqa: E731
    lj = lambda i, a, b: [(i, j) for j in range(a, b + 1)]  # noqa: E731
    ALL = range(1, 15)
    # two-story block i0-43, j6-33, with the brick front wing i0-13 coming forward to j0
    wall(li(0, 0, 13), ALL, "brick")                      # wing front (gable faces the street)
    wall(lj(13, 0, 5), ALL, "brick")                      # wing side facing the porch
    wall(lj(0, 0, 33), ALL, "siding")                     # left side (big gable)
    wall(li(6, 13, 30), GROUND, "brick")                  # behind the porch
    wall(li(6, 31, 42), GROUND, "inner")                  # inside the garage, holds up the room above
    wall(li(6, 13, 43), UPPER, "siding")                  # upstairs front
    wall(li(33, 0, 43), ALL, "siding")                    # back
    wall(lj(43, 6, 21), GROUND, "inner")                  # inside the garage
    wall(lj(43, 22, 33), GROUND, "siding")
    wall(lj(43, 6, 33), UPPER, "siding")
    # garage i31-55, j0-21 (one story + white fascia course)
    G = range(1, 8)
    wall(li(0, 31, 55), G, "brick")
    wall(lj(31, 1, 5), G, "brick")
    wall(lj(55, 1, 21), G, "siding")
    wall(li(21, 44, 54), G, "siding")
    wall(li(0, 31, 55) + lj(31, 1, 5) + lj(55, 1, 21) + li(21, 44, 54), [8], "white")
    # porch: two square white columns, white beam from the wing to the garage
    wall(li(0, 14, 30), [8], "white")
    for (i, j) in ((15, 0), (22, 0)):
        wall([(i, j)], [6, 7], "white")
    # garage door i36-51, k1-6: grooved white panels + a row of windows
    for i in range(36, 52):
        for k in range(1, 6):
            mat[(i, 0, k)] = "gdoor"
        mat[(i, 0, 6)] = "white" if (i - 36) % 3 == 0 else "gwin"
    # front door sidelight (glass bricks)
    for k in range(1, 6):
        mat[(16, 6, k)] = "sidelight"
    mat[(16, 6, 6)] = "white"
    # concrete foundation course under walls, porch slab and front walk
    for (i, j, k) in list(mat):
        if k == 1 and mat[(i, j, k)] not in ("gdoor",):
            mat[(i, j, 0)] = "found"
    for i in range(36, 52):
        mat[(i, 0, 0)] = "found"
    for i in range(14, 31):
        for j in range(0, 6):
            mat[(i, j, 0)] = "found"

    # openings: (frame, glass, w, h, face, start, fixed, bottom layer, frame color, glass color)
    W22, W23 = ("60592", "60601", 2, 2), ("60593", "60602", 2, 3)
    openings = []

    def win(kind, face, a, fixed, kb, glass=GLASS):
        openings.append((*kind, face, a, fixed, kb, WHITE, glass))

    def double_hung(face, a, fixed, kb):
        win(W22, face, a, fixed, kb)
        win(W22, face, a, fixed, kb + 2)

    F, B, L, R = (0, -1), (0, 1), (-1, 0), (1, 0)
    for a in (3, 5, 7, 9):                       # wing: big double windows, both floors
        double_hung(F, a, 0, 3)
        double_hung(F, a, 0, 10)
    openings.append(("60596", "60623", 4, 6, F, 17, 6, 1, WHITE, "Black"))   # front door
    win(W22, F, 25, 6, 3)                        # small window right of the door
    for a in (15, 25, 36):                       # upstairs front
        win(W22, F, a, 6, 12)
    # back (from the Redfin back photo): three upstairs windows, back door, windows below
    for a in (6, 19, 31):
        double_hung(B, a, 33, 10)
    openings.append(("60596", "60623", 4, 6, B, 34, 33, 1, WHITE, "White"))
    for a in (17, 19, 21):
        double_hung(B, a, 33, 3)
    win(W22, B, 27, 33, 4)
    for a in (4, 6):
        double_hung(B, a, 33, 3)
    # sides
    double_hung(R, 26, 43, 10)
    win(W22, R, 9, 55, 4)

    # gable vents: (face, wall coord, seam start, layer, wall material)
    vents = [(F, 0, 6, 17), (F, 6, 36, 16), (L, 0, 19, 24)]
    lamps = [(F, 0, 34, 4), (F, 0, 53, 4), (F, 6, 22, 4)]
    return mat, openings, vents, lamps


# roof regions: (name, i0, i1, j0, j1, eave layer, eave dirs, run)   run 1 = 45 deg, run 2 = 33 deg
ROOF_REGIONS = [
    ("main", 0, 43, 6, 33, E2, {(0, -1), (0, 1), (1, 0)}, 1),
    ("wing", 0, 13, 0, 13, E2, {(-1, 0), (1, 0)}, 1),
    ("dormer", 33, 40, 6, 10, E2, {(-1, 0), (1, 0)}, 1),
    ("garage", 31, 55, 0, 21, E1, {(0, -1), (0, 1), (1, 0)}, 2),
    ("porch shed", 24, 30, 0, 5, E1, {(0, -1)}, 2),
    ("porch gable", 14, 23, 0, 5, E1, {(-1, 0), (1, 0)}, 2),
]


def region_c(r, i, j):
    _, i0, i1, j0, j1, E, eaves, run = r
    dist = {d: {(-1, 0): i - i0, (1, 0): i1 - i, (0, -1): j - j0, (0, 1): j1 - j}[d] for d in eaves}
    c = min(dist.values())
    return c, frozenset(d for d, v in dist.items() if v == c)


def in_rect(r, i, j):
    return r[1] <= i <= r[2] and r[3] <= j <= r[4]


def roof_field():
    h, owner = {}, {}
    for r in ROOF_REGIONS:
        for i in range(r[1], r[2] + 1):
            for j in range(r[3], r[4] + 1):
                c, _ = region_c(r, i, j)
                v = r[5] + c // r[7]
                if (i, j) not in h or v >= h[(i, j)]:
                    h[(i, j)], owner[(i, j)] = v, r
    return h, owner


def roof_roles(h, owner, mat):
    """role per (i, j, layer): ("S", dirs, phase, run) sloped top | ("F",) flat with studs (under the next row)."""
    roles, tucks = {}, set()
    for (i, j), v in h.items():
        r = owner[(i, j)]
        c, dirs = region_c(r, i, j)
        run = r[7]
        roles[(i, j, v)] = ("S", dirs, c % run, run)
        if c % run == 0 and v - 1 >= r[5]:
            roles[(i, j, v - 1)] = ("F",)
    # the last row of a roof that runs into a taller wall tucks its flat back cell into that wall
    for (i, j), v in h.items():
        r = owner[(i, j)]
        c, dirs = region_c(r, i, j)
        if c % r[7] != r[7] - 1:
            continue
        for d in dirs:
            b = (i - d[0], j - d[1])
            if owner.get(b) is not r and (b[0], b[1], v) in mat and (b[0], b[1], v) not in roles:
                roles[(b[0], b[1], v)] = ("F",)
                tucks.add((b[0], b[1], v))
    return roles, tucks


RAKE_SIDES = {"main": (-1, 0), "wing": (0, -1), "dormer": (0, -1), "porch gable": (0, -1)}


def rake_cells(h, owner, mat):
    """Outermost column of each gable that faces out (over its gable wall): white trim slopes."""
    out = set()
    for (i, j), v in h.items():
        r = owner[(i, j)]
        side = RAKE_SIDES.get(r[0])
        if side is None:
            continue
        edge = {(-1, 0): i == r[1], (1, 0): i == r[2], (0, -1): j == r[3], (0, 1): j == r[4]}[side]
        if edge and (i, j, r[5] - 1) in mat:
            out.add((i, j))
    return out


# roof templates in the part's own frame: ((x, z), role); role ("S", dirs, phase) or ("F",)
def _row(xs, cells):
    return [((x, z), role) for x in xs for (z, role) in cells]


S0 = lambda *d: ("S", frozenset(d), 0)  # noqa: E731
S1 = lambda *d: ("S", frozenset(d), 1)  # noqa: E731
FF = ("F",)
N, P = (0, -1), (0, 1)
T45 = [  # run 1
    ("3037", _row((-30, -10, 10, 30), [(-20, S0(N)), (0, FF)])),
    ("3038", _row((-20, 0, 20), [(-20, S0(N)), (0, FF)])),
    ("3039", _row((-10, 10), [(-20, S0(N)), (0, FF)])),
    ("3040b", _row((0,), [(-20, S0(N)), (0, FF)])),
    ("3043", _row((-10, 10), [(-10, S0(N)), (10, S0(P))])),
    ("3044c", _row((0,), [(-10, S0(N)), (10, S0(P))])),
    ("3045", [((0, 0), FF), ((0, -20), S0(N)), ((20, 0), S0((1, 0))), ((20, -20), S0(N, (1, 0)))]),
    ("3048b", [((-10, 0), S0(N, (-1, 0))), ((10, 0), S0(N, (1, 0)))]),
]
T33 = [  # run 2
    ("3297", _row((-30, -10, 10, 30), [(-40, S0(N)), (-20, S1(N)), (0, FF)])),
    ("3298", _row((-10, 10), [(-40, S0(N)), (-20, S1(N)), (0, FF)])),
    ("4286", _row((0,), [(-40, S0(N)), (-20, S1(N)), (0, FF)])),
    ("3299", _row((-30, -10, 10, 30), [(-10, S0(N)), (10, S0(P))])),
    ("3300", _row((-10, 10), [(-10, S0(N)), (10, S0(P))])),
]


def _corner33():
    cells = []
    for a in range(3):          # a = distance from the -z eave, b = distance from the +x eave
        for b in range(3):
            x, z = (2 - b) * 20, (a - 2) * 20
            if a == 2 and b == 2:
                cells.append(((x, z), FF)); continue
            c = min(a, b)
            dirs = ([N] if a == c else []) + ([(1, 0)] if b == c else [])
            cells.append(((x, z), ("S", frozenset(dirs), c % 2)))
    return cells


T33.append(("3675", _corner33()))
RAKE = {1: [("3040b", T45[3][1])], 2: [("4286", T33[2][1])]}


def rot2(m, v):
    x, _, z = mat_apply(m, (v[0], 0, v[1]))
    return (round(x), round(z))


def _fits(model_todo, roles, cell, part, tmpl, run, relaxed, only=None):
    best = None
    for face, m in ROT.items():
        rt = []
        for (xz, role) in tmpl:
            w = rot2(m, xz)
            rr = ("S", frozenset(rot2(m, d) for d in role[1]), role[2]) if role[0] == "S" else FF
            rt.append((w, rr))
        for (w0, _) in rt:
            ox, oz = X(cell[0]) - w0[0], Z(cell[1]) - w0[1]
            cells, ok, inexact = [], True, 0
            for (w, rr) in rt:
                ci, cj = (ox + w[0] - 10) / 20, (oz + w[1] - 10) / 20
                if ci != int(ci) or cj != int(cj):
                    ok = False; break
                c = (int(ci), int(cj), cell[2])
                want = roles.get(c)
                if c not in model_todo or want is None or (only is not None and (c[0], c[1]) not in only):
                    ok = False; break
                if rr[0] == "F":
                    if want[0] != "F":
                        ok = False; break
                else:
                    if want[0] != "S" or want[3] != run or want[2] != rr[2]:
                        ok = False; break
                    if want[1] != rr[1]:
                        if relaxed and rr[1] <= want[1]:
                            inexact += 1
                        else:
                            ok = False; break
                cells.append((c, rr))
            if ok:
                score = (len(cells) - 2 * inexact, -inexact)
                if best is None or score > best[0]:
                    best = (score, part, m, (ox, oz), cells)
    return best


def place_roof(model, roles, rake):
    todo = set(roles)
    run_of = {c: r[3] for c, r in roles.items() if r[0] == "S"}

    def put(best, cell, color):
        _, part, m, (ox, oz), cells = best
        for c, _ in cells:
            todo.discard(c)
        studs = [c for c, rr in cells if rr[0] == "F"]
        model.add(part, color, (ox, top_y(cell[2]), oz), m, [c for c, _ in cells], cell[2], "roof", studs=studs)

    # 1) white rake trim on gable edges
    for cell in sorted(todo, key=lambda c: (c[2], c[1], c[0])):
        if cell not in todo or (cell[0], cell[1]) not in rake or roles[cell][0] != "S":
            continue
        run = roles[cell][3]
        for part, tmpl in RAKE[run]:
            b = _fits(todo, roles, cell, part, tmpl, run, False, only=rake)
            if b:
                put(b, cell, WHITE); break
    # 2) everything else, lowest layer first, corners first
    unmatched = []

    def prio(c):
        r = roles[c]
        return (c[2], not (r[0] == "S" and len(r[1]) > 1), c[1], c[0])
    for cell in sorted(todo, key=prio):
        if cell not in todo:
            continue
        r = roles[cell]
        runs = [r[3]] if r[0] == "S" else sorted({run_of.get((cell[0] + a, cell[1] + b, cell[2]), 1)
                                                 for a in (-2, -1, 0, 1, 2) for b in (-2, -1, 0, 1, 2)})
        best = None
        for relaxed in (False, True):
            for run in runs:
                for part, tmpl in (T45 if run == 1 else T33):
                    b = _fits(todo, roles, cell, part, tmpl, run, relaxed)
                    if b and (best is None or b[0] > best[0]):
                        best = b
            if best:
                break
        if best is None:
            unmatched.append((cell, r))
            todo.discard(cell)
            continue
        put(best, cell, ROOF)
    return unmatched


def brick_layer(model, cells_by_mat, k):
    """Greedy running-bond bricking of one layer; prefers bricks that sit on 2+ bricks below."""
    below = {(c[0], c[1]): n for c, n in model.cells.items() if c[2] == k - 1}
    for mname, cells in cells_by_mat.items():
        color, sizes = MATS[mname]
        free = set(cells)

        def nbc(c):
            return sum((c[0] + d[0], c[1] + d[1]) in free for d in DIRS4)
        order = sorted(cells, key=lambda c: (nbc(c), c[0], c[1]) if k % 2 else (nbc(c), c[1], c[0]))
        for c in order:
            if c not in free:
                continue
            best = None
            for (w, d), part in sizes.items():
                for (ww, dd) in {(w, d), (d, w)}:
                    for oi in range(ww):
                        for oj in range(dd):
                            i0, j0 = c[0] - oi, c[1] - oj
                            fp = [(i0 + a, j0 + b) for a in range(ww) for b in range(dd)]
                            if not all(p in free for p in fp):
                                continue
                            under = {below[p] for p in fp if p in below}
                            # avoid seams right above seams: reward spanning 2 bricks below
                            score = (len(under) > 0, min(len(under), 2), ww * dd)
                            if best is None or score > best[0]:
                                best = (score, part, i0, j0, ww, dd, fp)
            if best is None:
                raise RuntimeError(f"no {mname} brick fits at {c} layer {k}")
            _, part, i0, j0, ww, dd, fp = best
            for p in fp:
                free.discard(p)
            cx, cz = (X(i0) + X(i0 + ww - 1)) / 2, (Z(j0) + Z(j0 + dd - 1)) / 2
            rot = ROT[(0, -1)] if ww >= dd else ALONG_J
            model.add(part, color, (cx, top_y(k), cz), rot, [(p[0], p[1], k) for p in fp], k, "brick", mat=mname)


def plates(model, footprint):
    for p in range(N_PLATES):
        free = set(footprint)
        below = {(c[0], c[1]): n for c, n in model.plate_cells.items() if c[2] == p - 1}
        for c in sorted(footprint, key=lambda c: (c[1], c[0]) if p == 0 else (c[0], c[1])):
            if c not in free:
                continue
            best = None
            for (w, d), part in PLATES.items():
                for (ww, dd) in {(w, d), (d, w)}:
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
            model.add(part, "Light Bluish Gray", (cx, -PLATE_H * (p + 1), cz), rot,
                      [(q[0], q[1], p) for q in fp], p, "plate", plate=True)


def _wall_cells(face, a, fixed, w):
    return [(a + t, fixed) for t in range(w)] if face[1] != 0 else [(fixed, a + t) for t in range(w)]


def _out_pos(face, i, j, k, along, out):
    """point `out` LDU in front of the wall face of cell (i,j,k), `along` LDU along the wall, 10 below top."""
    fx, fz = face
    ax, az = (1, 0) if fx == 0 else (0, 1)
    return (X(i) + ax * along + fx * (10 + out), top_y(k) + 10, Z(j) + az * along + fz * (10 + out))


def build():
    m = Model()
    mat, openings, vents, lamps = plan()
    foot = {(i, j) for i in range(0, 44) for j in range(0, 34)} | \
           {(i, j) for i in range(44, 56) for j in range(0, 22)}
    plates(m, sorted(foot))

    # windows and doors carve their cells out of the walls
    for (part, glass, w, hgt, face, a, fixed, kb, fcol, gcol) in openings:
        cij = _wall_cells(face, a, fixed, w)
        cells = [(i, j, k) for (i, j) in cij for k in range(kb, kb + hgt)]
        for c in cells:
            mat.pop(c, None)
        cx, cz = sum(X(c[0]) for c in cij) / w, sum(Z(c[1]) for c in cij) / w
        y = top_y(kb + hgt - 1)
        rot = ROT[face]
        n = m.add(part, fcol, (cx, y, cz), rot, cells, kb, "opening", studs=[(i, j, kb + hgt - 1) for (i, j) in cij])
        if part == "60596":
            off = mat_apply(rot, (-32, 0, 5))
            m.attach(glass, gcol, (cx + off[0], y + off[1], cz + off[2]), rot, n, kb)
        else:
            m.attach(glass, gcol, (cx, y, cz), rot, n, kb)

    # porch columns (1x1x5 pillar + two 1x1 bricks from the white material)
    for (i, j) in ((15, 0), (22, 0)):
        m.add("2453b", WHITE, (X(i), top_y(5), Z(j)), ROT[(0, -1)], [(i, j, k) for k in range(1, 6)], 1, "post",
              studs=[(i, j, 5)])

    # roof field, roles, gable fill, fascia
    h, owner = roof_field()
    roles, tucks = roof_roles(h, owner, mat)
    for c in tucks:
        mat.pop(c, None)
    rake = rake_cells(h, owner, mat)
    tops, top_mat = defaultdict(lambda: -1), {}
    for (i, j, k), mm in mat.items():
        if k > tops[(i, j)]:
            tops[(i, j)], top_mat[(i, j)] = k, mm
    for (i, j), top in list(tops.items()):
        if (i, j) not in h or top < owner[(i, j)][5] - 1:     # only real walls (not the porch slab)
            continue
        base = top_mat[(i, j)]
        fill = {"white": "siding", "inner": "siding", "gdoor": "brick"}.get(base, base)
        low = min([k for (a, b, k) in roles if (a, b) == (i, j) and k > top] or [top + 1])
        for k in range(top + 1, low):
            mat[(i, j, k)] = fill
    # white fascia course under every eave
    for r in ROOF_REGIONS:
        for i in range(r[1], r[2] + 1):
            for j in range(r[3], r[4] + 1):
                c, _ = region_c(r, i, j)
                cell = (i, j, r[5] - 1)
                if c == 0 and mat.get(cell) in ("brick", "siding", "inner") and (
                        (i, j, r[5]) not in mat or r[0] == "main"):
                    mat[cell] = "white"
    # round gable vents: two 1x1 bricks with side stud + jumper + 2x2 round tile
    vent_bricks = []
    for (face, fixed, a, k) in vents:
        cij = _wall_cells(face, a, fixed, 2)
        for (i, j) in cij:
            vent_bricks.append((face, i, j, k, mat.pop((i, j, k))))
    lamp_bricks = []
    for (face, fixed, a, k) in lamps:
        (i, j), = _wall_cells(face, a, fixed, 1)
        lamp_bricks.append((face, i, j, k, mat.pop((i, j, k))))


    # walls, layer by layer (vent + lamp bricks go in with their layer)
    side_bricks = vent_bricks + lamp_bricks
    top_k = max(k for (_, _, k) in mat)
    for k in range(0, top_k + 1):
        by = defaultdict(list)
        for (i, j, kk), mm in mat.items():
            if kk == k:
                by[mm].append((i, j))
        brick_layer(m, by, k)
        for (face, i, j, kk, mm) in side_bricks:
            if kk == k:
                m.add("87087", MATS[mm][0], (X(i), top_y(k), Z(j)), ROT[face], [(i, j, k)], k, "brick", mat=mm,
                      side=face)
    # vent covers + lamps
    by_cell = {(p["cells"][0]): n for n, p in enumerate(m.pieces) if p["part"] == "87087"}
    for (face, fixed, a, k) in vents:
        (i1, j1), (i2, j2) = _wall_cells(face, a, fixed, 2)
        n1 = by_cell[(i1, j1, k)]
        rot = mat_mul(ROT[face], OUTWARD)
        jp = _out_pos(face, i1, j1, k, 10, 8)
        nj = m.attach("15573", WHITE, jp, rot, n1, k)
        m.pieces[nj]["also"] = by_cell[(i2, j2, k)]
        m.attach("14769", WHITE, _out_pos(face, i1, j1, k, 10, 16), rot, n1, k)
    for (face, fixed, a, k) in lamps:
        (i, j), = _wall_cells(face, a, fixed, 1)
        n = by_cell[(i, j, k)]
        rot = mat_mul(ROT[face], OUTWARD)
        m.attach("3062b", "Black", _out_pos(face, i, j, k, 0, 24), rot, n, k)
        m.attach("6141", GLASS, _out_pos(face, i, j, k, 0, 32), rot, n, k)

    # smooth concrete on the porch and front walk: tiles over the slab studs
    TILES = {(2, 4): "87079", (1, 4): "2431", (2, 2): "3068b", (1, 2): "3069b", (1, 1): "3070b"}
    free = {(i, j) for i in range(14, 31) for j in range(0, 6)
            if (i, j, 0) in m.cells and (i, j, 1) not in m.cells}
    for c in sorted(free, key=lambda c: (c[1], c[0])):
        if c not in free:
            continue
        for (w, d), part in sorted(TILES.items(), key=lambda t: -t[0][0] * t[0][1]):
            got = None
            for (ww, dd) in {(w, d), (d, w)}:
                fp = [(c[0] + a, c[1] + b) for a in range(ww) for b in range(dd)]
                if all(q in free for q in fp):
                    got = (ww, dd, fp); break
            if got:
                ww, dd, fp = got
                for q in fp:
                    free.discard(q)
                cx, cz = (X(c[0]) + X(c[0] + ww - 1)) / 2, (Z(c[1]) + Z(c[1] + dd - 1)) / 2
                rot = ROT[(0, -1)] if ww >= dd else ALONG_J
                m.pieces.append(dict(part=part, color="Light Bluish Gray", pos=(cx, top_y(0) - 8, cz), rot=rot,
                                     cells=[], foot=[(q[0], q[1], 1) for q in fp], layer=1, kind="tile",
                                     plate=False, studs=set(), rests_on=sorted({m.cells[(q[0], q[1], 0)] for q in fp})))
                break

    unmatched = place_roof(m, roles, rake)
    # hidden supports where roofs meet (and any tucked cell no roof part used goes back to wall)
    flat, slopes_left = defaultdict(lambda: defaultdict(list)), []
    for (c, r) in unmatched:
        if r[0] == "F":
            flat[c[2]]["support" if c not in tucks else "siding"].append((c[0], c[1]))
        else:
            slopes_left.append((c, r))
    for k in sorted(flat):
        brick_layer(m, flat[k], k)
    return m, slopes_left, roles


# ----------------------------------------------------------------- checks
def check(m):
    """Real-build checks: every piece clicks onto studs of the piece under it (or is held from above by
    the piece over it), nothing sits on a sloped or smooth top, and the whole model is one connected part."""
    problems = []
    stud = {}
    for n, p in enumerate(m.pieces):
        for c in p["studs"]:
            stud[c] = n
    parent = list(range(len(m.pieces)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a

    def union(a, b):
        parent[find(a)] = find(b)

    down = defaultdict(int)
    top_plate = {(c[0], c[1]): n for c, n in m.plate_cells.items() if c[2] == N_PLATES - 1}
    for n, p in enumerate(m.pieces):
        if p.get("rests_on"):
            for q in p["rests_on"]:
                union(n, q)
            continue
        if p.get("parent") is not None:
            union(n, p["parent"])
            if p.get("also") is not None:
                union(n, p["also"])
            continue
        if p["plate"]:
            for c in p["cells"]:
                q = m.plate_cells.get((c[0], c[1], c[2] - 1))
                if c[2] > 0 and q is not None:
                    union(n, q)
            continue
        for (i, j, k) in p["cells"]:
            if k != p["layer"]:
                continue
            if k == 0:
                if (i, j) in top_plate:
                    union(n, top_plate[(i, j)]); down[n] += 1
                continue
            q = m.cells.get((i, j, k - 1))
            if q is None or q == n:
                continue
            if (i, j, k - 1) in stud:
                union(n, q); down[n] += 1
            else:
                problems.append(f"{p['part']} at {(i, j, k)} sits on the smooth/sloped top of {m.pieces[q]['part']}")
    held_from_above = 0
    for n, p in enumerate(m.pieces):
        if p.get("parent") is not None or p["plate"] or down[n] or p.get("rests_on"):
            continue
        above = [m.cells.get((c[0], c[1], c[2] + 1)) for c in p["studs"]]
        above = [q for q in above if q is not None and q != n]
        if above:
            held_from_above += 1
        else:
            problems.append(f"{p['part']} at {p['cells'][:2]} is not attached to anything")
    roots = {find(n) for n in range(len(m.pieces))}
    return problems, len(roots), held_from_above


def write_ldr(m, path):
    lines = ["0 Izzy's House (detailed)", "0 Name: house.ldr", "0 Author: tools/house2_model.py", ""]
    for p in m.pieces:
        x, y, z = p["pos"]
        lines.append(f"1 {COLORS[p['color']][0]} {x:g} {y:g} {z:g} " + " ".join(f"{v:g}" for v in p["rot"])
                     + f" {p['part']}.dat")
    open(path, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    from collections import Counter
    os.makedirs(OUT, exist_ok=True)
    m, left, roles = build()
    probs, comps, held = check(m)
    print("pieces:", len(m.pieces), " unmatched roof cells:", len(left), " problems:", len(probs),
          " connected groups:", comps, " held from above:", held)
    for u in left[:30]:
        print("  roof", u)
    for p in probs[:30]:
        print("  ", p)
    print(Counter((p["part"], p["color"]) for p in m.pieces).most_common(60))
    write_ldr(m, os.path.join(OUT, "house.ldr"))
