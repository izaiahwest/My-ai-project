"""LEGO-style instruction booklet for the house, rendered with LeoCAD + the LDraw library.

python3 tools/house_booklet.py
  -> projects/lego-house/izzy_house_instructions.pdf, house.ldr (with steps),
     parts_list.csv, bricklink_wanted_list.xml, preview_front.png, preview_back.png
"""
import glob
import math
import os
import shutil
import subprocess
import sys
from collections import Counter, defaultdict

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
import importlib  # noqa: E402
H = importlib.import_module(os.environ.get("HOUSE_MODEL", "house_model"))
import ldraw_geom as G   # noqa: E402

OUT = os.path.abspath(H.OUT)
WORK = os.path.join(OUT, "_render")
PAGE = (1650, 1275)
BLUE = (209, 230, 245)
SUB_BG = (255, 248, 222)
SUB_EDGE = (214, 190, 120)
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
MAX_PER_STEP = getattr(H, "MAX_PER_STEP", 10)
CAM = ("30", "-35")
BL_ID = {"3040b": "3040", "3044b": "3044", "3048b": "3048", "60616a": "60616", "3062b": "3062b"}
BL_ID.update(getattr(H, "BUY_AS", {}))


def font(sz, b=False):
    return ImageFont.truetype(FONT_B if b else FONT, sz)


# ------------------------------------------------------------------ steps
def units_and_steps(m):
    """unit = main piece + the pieces that go on it before it is placed (glass, door, valley support)."""
    attached = defaultdict(list)
    for n, p in enumerate(m.pieces):
        par = p.get("parent", p.get("hang_parent"))
        if par is not None:
            attached[par].append(n)
    mains = [n for n, p in enumerate(m.pieces) if p.get("parent") is None and p.get("hang_parent") is None]

    def key_layer(n):
        p = m.pieces[n]
        return (0, p["layer"]) if p["plate"] else (1, p["layer"])

    by_layer = defaultdict(list)
    for n in mains:
        by_layer[key_layer(n)].append(n)
    steps = []
    for lk in sorted(by_layer):
        ns = by_layer[lk]

        def ang(n):
            cs = m.pieces[n]["cells"] or m.pieces[n]["foot"]
            ci = sum(c[0] for c in cs) / len(cs)
            cj = sum(c[1] for c in cs) / len(cs)
            c0 = getattr(H, "CENTER", (16, 10))
            return (math.atan2(cj - c0[1], ci - c0[0]) + math.pi * 0.75) % (2 * math.pi)
        ns.sort(key=ang)
        total = sum(1 + len(attached[n]) for n in ns)
        target = total / math.ceil(total / MAX_PER_STEP)
        cur, cnt = [], 0
        for n in ns:
            size = 1 + len(attached[n])
            if cur and (cnt >= target - 0.01 or cnt + size > MAX_PER_STEP):
                steps.append(cur); cur, cnt = [], 0
            cur.append(n); cnt += size
        if cur:
            steps.append(cur)
    return steps, attached


# ------------------------------------------------------------------ rendering
def leocad(ldr, png, w, h, angles=CAM, extra=(), lw=None):
    if os.environ.get("REUSE") and (os.path.exists(png) or os.path.exists(png.replace("step.png", "step01.png"))):
        return                      # REUSE=1: keep earlier renders, only rebuild the pages
    cmd = ["xvfb-run", "-a", "-s", "-screen 0 2000x1600x24", "leocad", "-l", G.LIB, "-i", png,
           "-w", str(w), "-h", str(h), "-ss", "6", "--aa-samples", "8", "--line-width", str(lw or 2),
           *(["--camera-angles", angles[0], angles[1]] if angles else []), "--orthographic", *extra, ldr]
    subprocess.run(cmd, check=True, capture_output=True)


def ldr_line(p):
    x, y, z = p["pos"]
    return (f"1 {H.COLORS[p['color']][0]} {x:g} {y:g} {z:g} " + " ".join(f"{v:g}" for v in p["rot"])
            + f" {p['part']}.dat")


def on_white(img):
    img = img.convert("RGBA")
    bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
    return Image.alpha_composite(bg, img).convert("RGB")


def trim(img, pad=6):
    """Crop white background and make it transparent."""
    img = on_white(img).convert("RGBA")
    px = img.load()
    W, Hh = img.size
    for y in range(Hh):
        for x in range(W):
            r, g, b, a = px[x, y]
            if r > 250 and g > 250 and b > 250:
                px[x, y] = (255, 255, 255, 0)
    bb = img.getbbox()
    if bb:
        img = img.crop((max(0, bb[0] - pad), max(0, bb[1] - pad), min(W, bb[2] + pad), min(Hh, bb[3] + pad)))
    return img


CAMERA = [str(v) for v in (*getattr(H, "CAM_POS", (-1668, -1765, -2636)), *getattr(H, "CAM_TGT", (320, -265, 200)))]


def render_all(m, steps, attached):
    if not os.environ.get("REUSE"):
        shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK, exist_ok=True)
    # cumulative steps
    lines = ["0 Izzy's House", "0 Name: house.ldr", "0 Author: tools/house_booklet.py", ""]
    for st in steps:
        for n in st:
            lines.append(ldr_line(m.pieces[n]))
            for a in attached[n]:
                lines.append(ldr_line(m.pieces[a]))
        lines.append("0 STEP")
    open(os.path.join(OUT, "house.ldr"), "w").write("\n".join(lines) + "\n")
    # one fixed camera for every step, so the house never jumps around and new parts can be found
    SR = getattr(H, "STEP_RES", 1500)
    leocad(os.path.join(OUT, "house.ldr"), os.path.join(WORK, "step.png"), SR, SR, None, lw=getattr(H, "LINE_WIDTH", 2),
           extra=("--fov", "20", "--camera-position-ldraw", *CAMERA, "0", "-1", "0", "-f", "1", "-t", str(len(steps))))
    shots = sorted(glob.glob(os.path.join(WORK, "step*.png")),
                   key=lambda f: int("".join(ch for ch in os.path.basename(f) if ch.isdigit())))
    assert len(shots) == len(steps), (len(shots), len(steps))
    # full model views
    for name, ang in (("front", ("28", "-35")), ("back", ("25", "145"))):
        leocad(os.path.join(OUT, "house.ldr"), os.path.join(WORK, f"full_{name}.png"), 1600, 1200, ang)
    # part icons
    icons = {}
    for p in m.pieces:
        key = (p["part"], p["color"])
        if key in icons:
            continue
        f = os.path.join(WORK, f"part_{p['part']}_{H.COLORS[p['color']][0]}.ldr")
        open(f, "w").write(f"1 {H.COLORS[p['color']][0]} 0 0 0 1 0 0 0 1 0 0 0 1 {p['part']}.dat\n")
        png = f[:-4] + ".png"
        leocad(f, png, 500, 500, ("30", "-35"))
        lo, hi = G.bbox(p["part"] + ".dat")
        size = max(hi - lo)
        img = trim(Image.open(png))
        target = max(48, min(230, size * 1.35))
        sc = target / max(img.size)
        icons[key] = img.resize((max(1, int(img.width * sc)), max(1, int(img.height * sc))), Image.LANCZOS)
    # sub-assemblies (unique by content)
    subs = {}
    for n, att in list(attached.items()):
        if not att:
            continue
        sig = sub_sig(m, n, att)
        if sig in subs:
            continue
        f = os.path.join(WORK, f"sub_{len(subs)}.ldr")
        base = m.pieces[n]
        ox, oy, oz = base["pos"]
        L = []
        for q in [n] + att:
            pp = dict(m.pieces[q])
            x, y, z = pp["pos"]
            pp["pos"] = (x - ox, y - oy, z - oz)
            L.append(ldr_line(pp))
        L.insert(1, "0 STEP")       # step 1: main part, step 2: with attachments
        open(f, "w").write("\n".join(L) + "\n")
        under = m.pieces[att[0]].get("hang_parent") is not None
        ang = ("-35", "-35") if under else ("15", "-30")
        leocad(f, f[:-4] + ".png", 700, 600, ang)
        subs[sig] = trim(Image.open(f[:-4] + ".png"))
    return shots, icons, subs


def sub_sig(m, n, att):
    def d(q):
        p = m.pieces[q]
        return (p["part"], p["color"])
    rel = []
    b = m.pieces[n]
    for q in att:
        p = m.pieces[q]
        # relative position in the main part's own frame (so rotated copies match)
        dx = [p["pos"][i] - b["pos"][i] for i in range(3)]
        r = b["rot"]
        loc = (r[0] * dx[0] + r[3] * dx[1] + r[6] * dx[2], r[1] * dx[0] + r[4] * dx[1] + r[7] * dx[2],
               r[2] * dx[0] + r[5] * dx[1] + r[8] * dx[2])
        rel.append((d(q), tuple(round(v) for v in loc)))
    return (d(n), tuple(sorted(rel)))


# ------------------------------------------------------------------ layout
def rounded(d, box, r, fill, outline=None, width=2):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def parts_box(counter, icons, max_w=760):
    items = sorted(counter.items(), key=lambda kv: (kv[0][1], -icons[kv[0]].width))
    pad, gap = 18, 22
    rows, row, x, rh = [], [], 0, 0
    for key, q in items:
        ic = icons[key]
        if row and x + ic.width + gap > max_w:
            rows.append((row, rh)); row, x, rh = [], 0, 0
        row.append((ic, q)); x += ic.width + gap; rh = max(rh, ic.height + 38)
    if row:
        rows.append((row, rh))
    W = max(sum(ic.width + gap for ic, _ in r) for r, _ in rows) + 2 * pad - gap
    Hh = sum(h for _, h in rows) + 2 * pad
    img = Image.new("RGBA", (W, Hh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rounded(d, [0, 0, W - 1, Hh - 1], 16, BLUE)
    y = pad
    for r, rh in rows:
        x = pad
        for ic, q in r:
            img.alpha_composite(ic, (x, y + rh - 38 - ic.height))
            d.text((x, y + rh - 34), f"{q}x", fill=(0, 0, 0), font=font(26, True))
            x += ic.width + gap
        y += rh
    return img


def sub_box(sub_img, parts_counter, icons, times):
    pb = parts_box(parts_counter, icons, max_w=420)
    sub = sub_img.copy()
    sub.thumbnail((380, 300))
    W = max(pb.width, sub.width) + 40
    Hh = pb.height + sub.height + 70
    img = Image.new("RGBA", (W, Hh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rounded(d, [0, 0, W - 1, Hh - 1], 18, SUB_BG, SUB_EDGE, 3)
    img.alpha_composite(pb, (20, 20))
    d.text((W // 2, pb.height + 28), "▼", fill=(120, 120, 120), font=font(26, True), anchor="mt")
    img.alpha_composite(sub, ((W - sub.width) // 2, pb.height + 60))
    if times > 1:
        d.text((W - 20, Hh - 16), f"{times}x", fill=(0, 0, 0), font=font(40, True), anchor="rb")
    return img


def page_footer(d, n):
    d.text((PAGE[0] - 50, PAGE[1] - 45), str(n), fill=(0, 0, 0), font=font(30, True), anchor="rb")


def build_pdf(m, steps, attached, shots, icons, subs, path):
    pages = []
    total_parts = len(m.pieces)

    # cover
    cov = Image.new("RGB", PAGE, (30, 60, 110))
    d = ImageDraw.Draw(cov)
    full = trim(Image.open(os.path.join(WORK, "full_front.png")))
    full.thumbnail((1150, 950))
    cov.paste(full, (PAGE[0] - full.width - 70, (PAGE[1] - full.height) // 2 + 40), full)
    d.text((80, 90), "IZZY'S", fill="white", font=font(90, True))
    d.text((80, 190), "HOUSE", fill=(255, 205, 40), font=font(130, True))
    d.text((84, 350), "Brick-built model", fill=(220, 230, 245), font=font(34))
    rounded(d, [80, PAGE[1] - 200, 430, PAGE[1] - 80], 20, (255, 205, 40))
    d.text((255, PAGE[1] - 140), f"{total_parts} pcs", fill=(20, 20, 20), font=font(52, True), anchor="mm")
    pages.append(cov)

    page_no = 1
    for s, st in enumerate(steps):
        page_no += 1
        pg = Image.new("RGB", PAGE, "white")
        d = ImageDraw.Draw(pg)
        # parts for this step: loose parts (main pieces without attachments) + sub-assemblies
        loose = Counter()
        subs_here = Counter()
        sub_parts = {}
        for n in st:
            if attached[n]:
                sig = sub_sig(m, n, attached[n])
                subs_here[sig] += 1
                sub_parts[sig] = Counter((m.pieces[q]["part"], m.pieces[q]["color"]) for q in [n] + attached[n])
            else:
                p = m.pieces[n]
                loose[(p["part"], p["color"])] += 1
        # model picture
        img = trim(Image.open(shots[s]))
        sc = min(1180 / img.width, 1080 / img.height)
        img = img.resize((int(img.width * sc), int(img.height * sc)), Image.LANCZOS)
        pg.paste(img, (PAGE[0] - img.width - 50, (PAGE[1] - img.height) // 2 + 10), img)
        # left column: parts box, step number, sub-builds
        y = 40
        if loose:
            pb = parts_box(loose, icons)
            pg.paste(pb, (40, y), pb); y += pb.height + 10
        d.text((44, y), str(s + 1), fill=(0, 0, 0), font=font(92, True)); y += 120
        for sig, times in subs_here.items():
            sb = sub_box(subs[sig], sub_parts[sig], icons, times)
            if y + sb.height > PAGE[1] - 40:
                sb.thumbnail((sb.width, PAGE[1] - 40 - y))
            pg.paste(sb, (40, y), sb); y += sb.height + 16
        page_footer(d, page_no)
        pages.append(pg)

    # finished model
    page_no += 1
    pg = Image.new("RGB", PAGE, "white")
    d = ImageDraw.Draw(pg)
    f1 = trim(Image.open(os.path.join(WORK, "full_front.png"))); f1.thumbnail((1000, 900))
    f2 = trim(Image.open(os.path.join(WORK, "full_back.png"))); f2.thumbnail((560, 480))
    pg.paste(f1, (40, 120), f1)
    pg.paste(f2, (PAGE[0] - f2.width - 40, PAGE[1] - f2.height - 90), f2)
    page_footer(d, page_no)
    pages.append(pg)

    # inventory
    inv = Counter((p["part"], p["color"]) for p in m.pieces)
    items = sorted(inv.items(), key=lambda kv: (kv[0][1], kv[0][0]))
    cols, cw, ch = 7, 225, 205
    per_page = cols * 5
    for start in range(0, len(items), per_page):
        page_no += 1
        pg = Image.new("RGB", PAGE, "white")
        d = ImageDraw.Draw(pg)
        rounded(d, [30, 30, PAGE[0] - 30, PAGE[1] - 80], 20, (236, 242, 248))
        for k, ((part, color), q) in enumerate(items[start:start + per_page]):
            x = 55 + (k % cols) * cw
            y = 55 + (k // cols) * ch
            ic = icons[(part, color)].copy()
            ic.thumbnail((cw - 30, ch - 75))
            pg.paste(ic, (x + (cw - 20 - ic.width) // 2, y + 10 + (ch - 85 - ic.height)), ic)
            d.text((x + 8, y + ch - 68), f"{q}x", fill=(0, 0, 0), font=font(26, True))
            d.text((x + 8, y + ch - 36), f"#{BL_ID.get(part, part)} · {color}", fill=(70, 70, 70), font=font(14))
        page_footer(d, page_no)
        pages.append(pg)
    pages[0].save(path, save_all=True, append_images=pages[1:], resolution=150)
    return len(pages)


def availability(part, color):
    """(rebrickable id, n sets, last year, element ids) from the Rebrickable dump, or None."""
    try:
        import part_check
        return part_check.lookup(part, str(H.COLORS[color][0]))
    except Exception:
        return None


def write_lists(m):
    inv = Counter((p["part"], p["color"]) for p in m.pieces)
    rows = sorted(inv.items(), key=lambda kv: (kv[0][1], kv[0][0]))
    import csv
    with open(os.path.join(OUT, "parts_list.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Part #", "Part", "Color", "Qty", "BrickLink part", "BrickLink color id",
                    "LEGO sets it came in (Rebrickable)", "Last year made", "LEGO element ID"])
        for (part, color), q in rows:
            av = availability(BL_ID.get(part, part) if part in getattr(H, "BUY_AS", {}) else part, color)
            w.writerow([part, G.title(part + ".dat"), color, q, BL_ID.get(part, part), H.COLORS[color][1],
                        *(av[1:3] if av else ("not found", "")), (av[3][-1] if av and av[3] else "")])
    items = [f"  <ITEM><ITEMTYPE>P</ITEMTYPE><ITEMID>{BL_ID.get(part, part)}</ITEMID>"
             f"<COLOR>{H.COLORS[color][1]}</COLOR><MINQTY>{q}</MINQTY></ITEM>" for (part, color), q in rows]
    open(os.path.join(OUT, "bricklink_wanted_list.xml"), "w").write("<INVENTORY>\n" + "\n".join(items) + "\n</INVENTORY>\n")
    return rows


def main():
    m, left, _ = H.build()
    probs, comps = H.check(m)[:2]
    assert not left and not probs and comps == 1, (left, probs, comps)
    steps, attached = units_and_steps(m)
    # every piece appears exactly once
    seen = Counter()
    for st in steps:
        for n in st:
            seen[n] += 1
            for a in attached[n]:
                seen[a] += 1
    assert len(seen) == len(m.pieces) and max(seen.values()) == 1
    shots, icons, subs = render_all(m, steps, attached)
    pages = build_pdf_v2(m, steps, attached, shots, icons, subs, os.path.join(OUT, "izzy_house_instructions.pdf"))
    rows = write_lists(m)
    for name in ("front", "back"):
        im = trim(Image.open(os.path.join(WORK, f"full_{name}.png")))
        bg = Image.new("RGB", im.size, "white"); bg.paste(im, mask=im)
        bg.save(os.path.join(OUT, f"preview_{name}.png"))
    print(f"pieces {len(m.pieces)}  steps {len(steps)}  pages {pages}  part types {len(rows)}")



# ================================================================== manual-style layout (v2)
PAPER = (226, 228, 230)
INK = (40, 40, 40)
YELLOW_BOX = (247, 238, 196)
RED = (214, 26, 26)


def diff_targets(prev, cur, max_n=3):
    """Where did new parts appear? Compare two renders from the same fixed camera."""
    import numpy as np
    a = np.asarray(prev.convert("RGB"), dtype=np.int16)
    b = np.asarray(cur.convert("RGB"), dtype=np.int16)
    mask = (np.abs(a - b).sum(2) > 60)
    if mask.sum() < 30:
        return []
    # cluster on a coarse grid
    g = 24
    Hh, W = mask.shape
    cells = {}
    for y in range(0, Hh, g):
        for x in range(0, W, g):
            c = int(mask[y:y + g, x:x + g].sum())
            if c > g * g * 0.08:
                cells[(x // g, y // g)] = c
    seen, groups = set(), []
    for c in cells:
        if c in seen:
            continue
        stack, grp = [c], []
        seen.add(c)
        while stack:
            u = stack.pop(); grp.append(u)
            for dx in (-2, -1, 0, 1, 2):
                for dy in (-2, -1, 0, 1, 2):
                    v = (u[0] + dx, u[1] + dy)
                    if v in cells and v not in seen:
                        seen.add(v); stack.append(v)
        w = sum(cells[u] for u in grp)
        cx = sum((u[0] + .5) * g * cells[u] for u in grp) / w
        cy = sum((u[1] + .5) * g * cells[u] for u in grp) / w
        top = min(u[1] for u in grp) * g
        groups.append((w, cx, cy, top))
    groups.sort(reverse=True)
    return [(cx, cy, top) for w, cx, cy, top in groups[:max_n] if w > 400]


def red_arrow(d, tip, length=95, ang=-60, width=9):
    a = math.radians(ang)
    tail = (tip[0] - length * math.cos(a), tip[1] + length * math.sin(a))
    ux, uy = (tip[0] - tail[0]) / length, (tip[1] - tail[1]) / length
    base = (tip[0] - ux * 26, tip[1] - uy * 26)
    d.line([tail, base], fill=RED, width=width)
    px, py = -uy, ux
    d.polygon([tip, (base[0] + px * 16, base[1] + py * 16), (base[0] - px * 16, base[1] - py * 16)], fill=RED)


def parts_box_v2(counter, icons, max_w=640):
    items = sorted(counter.items(), key=lambda kv: (kv[0][1], -icons[kv[0]].width))
    pad, gap = 16, 20
    rows, row, x, rh = [], [], 0, 0
    for key, q in items:
        ic = icons[key].copy()
        ic.thumbnail((150, 120))
        if row and x + ic.width + gap > max_w:
            rows.append((row, rh)); row, x, rh = [], 0, 0
        row.append((ic, q)); x += ic.width + gap; rh = max(rh, ic.height + 30)
    if row:
        rows.append((row, rh))
    W = max(sum(ic.width + gap for ic, _ in r) for r, _ in rows) + 2 * pad - gap
    Hh = sum(h for _, h in rows) + 2 * pad
    img = Image.new("RGBA", (max(W, 90), Hh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rounded(d, [0, 0, img.width - 1, Hh - 1], 14, "white", (160, 160, 160), 2)
    y = pad
    for r, rh in rows:
        x = pad
        for ic, q in r:
            img.alpha_composite(ic, (x, y + rh - 30 - ic.height))
            d.text((x + ic.width // 2, y + rh - 24), f"{q}x", fill=INK, font=font(18), anchor="mt")
            x += ic.width + gap
        y += rh
    return img


def sub_box_v2(sub_img, counter, icons, times):
    pb = parts_box_v2(counter, icons, max_w=330)
    sub = sub_img.copy()
    sub.thumbnail((300, 230))
    W = max(pb.width, sub.width) + 36
    Hh = pb.height + sub.height + 54
    img = Image.new("RGBA", (W, Hh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # pale yellow panel with one big rounded corner, like a sub-build page
    d.rounded_rectangle([0, 0, W - 1, Hh - 1], radius=34, fill=YELLOW_BOX)
    d.rectangle([0, 0, 34, 34], fill=YELLOW_BOX)
    img.alpha_composite(pb, (18, 14))
    d.text((W // 2, pb.height + 22), "▼", fill=(90, 90, 90), font=font(22, True), anchor="mt")
    img.alpha_composite(sub, ((W - sub.width) // 2, pb.height + 46))
    if times > 1:
        d.text((W - 14, Hh - 10), f"{times}x", fill=INK, font=font(34, True), anchor="rb")
    return img


def footer_v2(d, page_no, total):
    y = PAGE[1] - 52
    d.line([90, y, PAGE[0] - 90, y], fill=(150, 150, 150), width=6)
    x = 90 + (PAGE[0] - 180) * page_no / total
    d.line([90, y, x, y], fill=(80, 80, 80), width=6)
    d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(80, 80, 80))
    d.text((40, y), str(page_no), fill=INK, font=font(22), anchor="lm")
    d.text((PAGE[0] - 40, y), str(page_no), fill=INK, font=font(22), anchor="rm")


def cover_v2(m, path_img):
    import random
    rnd = random.Random(7)
    W, Hh = PAGE
    cov = Image.new("RGB", PAGE)
    d = ImageDraw.Draw(cov)
    # sky: deep blue night at the top fading to bright day near the horizon
    for y in range(Hh):
        t = y / Hh
        top, mid = (14, 34, 92), (150, 200, 240)
        c = tuple(int(top[i] + (mid[i] - top[i]) * min(1, t / 0.62)) for i in range(3))
        d.line([0, y, W, y], fill=c)
    for _ in range(140):
        x, y = rnd.randrange(W), rnd.randrange(int(Hh * 0.35))
        r = rnd.choice((1, 1, 2, 3))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255))
    # mountains with snow caps
    def ridge(base_y, amp, col, snow, seed):
        rr = random.Random(seed)
        pts, x = [(0, Hh)], 0
        peaks = []
        while x <= W + 120:
            y = base_y - rr.uniform(0.3, 1.0) * amp
            pts.append((x, y)); peaks.append((x, y)); x += rr.randint(140, 260)
            pts.append((x, base_y - rr.uniform(0, 0.25) * amp)); x += rr.randint(80, 160)
        pts += [(W, Hh)]
        d.polygon(pts, fill=col)
        for (px, py) in peaks:
            d.polygon([(px, py), (px - 46, py + 52), (px - 14, py + 40), (px + 8, py + 58), (px + 44, py + 48)],
                      fill=snow)
    ridge(int(Hh * 0.62), 330, (128, 140, 160), (242, 246, 252), 3)
    ridge(int(Hh * 0.68), 210, (98, 112, 130), (230, 236, 245), 11)
    # meadow
    for y in range(int(Hh * 0.66), Hh):
        t = (y - Hh * 0.66) / (Hh * 0.34)
        c = (int(120 + 40 * t), int(170 - 20 * t), int(70 - 20 * t))
        d.line([0, y, W, y], fill=c)
    for _ in range(260):
        x, y = rnd.randrange(W), rnd.randrange(int(Hh * 0.7), Hh)
        d.line([x, y, x + rnd.randint(-4, 4), y - rnd.randint(6, 16)], fill=(70, 130, 50), width=2)
    # pine trees at the sides
    for (tx, ty, s) in ((80, 860, 1.0), (175, 900, 0.8), (1560, 840, 1.1), (1475, 910, 0.75)):
        d.rectangle([tx - 8 * s, ty, tx + 8 * s, ty + 40 * s], fill=(90, 60, 40))
        for k in range(4):
            yy = ty - k * 55 * s
            d.polygon([(tx, yy - 90 * s), (tx - (70 - k * 12) * s, yy + 10 * s), (tx + (70 - k * 12) * s, yy + 10 * s)],
                      fill=(30, 100 - k * 6, 60))
    # hero model with a soft shadow
    hero = trim(Image.open(path_img))
    sc = min(1250 / hero.width, 860 / hero.height)
    hero = hero.resize((int(hero.width * sc), int(hero.height * sc)), Image.LANCZOS)
    hx, hy = W - hero.width - 90, Hh - hero.height - 70
    shadow = Image.new("RGBA", PAGE, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse([hx + 40, hy + hero.height - 70, hx + hero.width - 20, hy + hero.height + 40],
                                   fill=(20, 50, 20, 110))
    from PIL import ImageFilter
    cov = Image.alpha_composite(cov.convert("RGBA"), shadow.filter(ImageFilter.GaussianBlur(24)))
    cov.alpha_composite(hero, (hx, hy))
    d = ImageDraw.Draw(cov)
    # red badge (original mark) + big outlined title
    d.rounded_rectangle([60, 55, 330, 255], radius=22, fill=(218, 30, 30), outline=(255, 215, 0), width=6)
    d.text((195, 128), "IZZY", fill="white", font=font(84, True), anchor="mm", stroke_width=5, stroke_fill=(40, 20, 20))
    d.text((195, 210), "BRICKWORKS", fill=(255, 225, 80), font=font(26, True), anchor="mm")
    d.text((370, 105), "MY HOUSE", fill="white", font=font(118, True), anchor="lm",
           stroke_width=9, stroke_fill=(20, 40, 90))
    d.text((376, 205), "No. 0001", fill="white", font=font(38, True), anchor="lm",
           stroke_width=4, stroke_fill=(20, 40, 90))
    d.rounded_rectangle([60, Hh - 170, 330, Hh - 70], radius=18, fill=(255, 205, 40), outline="white", width=4)
    d.text((195, Hh - 120), f"{len(m.pieces)} pcs", fill=(30, 30, 30), font=font(48, True), anchor="mm")
    return cov.convert("RGB")


def build_pdf_v2(m, steps, attached, shots, icons, subs, path):
    # common crop for all step renders (they share one camera)
    last = on_white(Image.open(shots[-1]))
    import numpy as np
    arr = np.asarray(last)
    nz = np.where((arr < 245).any(2))
    crop = (max(0, nz[1].min() - 20), max(0, nz[0].min() - 20), nz[1].max() + 20, nz[0].max() + 20)
    imgs = [on_white(Image.open(s)).crop(crop) for s in shots]

    per = getattr(H, "STEPS_PER_PAGE", 2)
    PANEL_W = PAGE[0] // per
    model_box = (PANEL_W - 70, 720 if per == 2 else 830)
    sc = min(model_box[0] / imgs[0].width, model_box[1] / imgs[0].height)

    n_step_pages = math.ceil(len(steps) / per)
    inv_items = sorted(Counter((p["part"], p["color"]) for p in m.pieces).items(), key=lambda kv: (kv[0][1], kv[0][0]))
    per_inv = 7 * 5
    total_pages = 1 + n_step_pages + 1 + math.ceil(len(inv_items) / per_inv)
    pages = [cover_v3(m)]
    page_no = 1

    for pstart in range(0, len(steps), per):
        page_no += 1
        pg = Image.new("RGB", PAGE, PAPER)
        d = ImageDraw.Draw(pg)
        if per == 2 and pstart + 1 < len(steps):
            d.line([PANEL_W, 40, PANEL_W, PAGE[1] - 90], fill=(120, 120, 120), width=2)
        for slot, s in enumerate(range(pstart, min(pstart + per, len(steps)))):
            st = steps[s]
            ox = slot * PANEL_W
            loose, subs_here, sub_parts = Counter(), Counter(), {}
            for n in st:
                if attached[n]:
                    sig = sub_sig(m, n, attached[n])
                    subs_here[sig] += 1
                    sub_parts[sig] = Counter((m.pieces[q]["part"], m.pieces[q]["color"]) for q in [n] + attached[n])
                else:
                    p = m.pieces[n]
                    loose[(p["part"], p["color"])] += 1
            # model, bottom of panel
            img = imgs[s].resize((int(imgs[s].width * sc), int(imgs[s].height * sc)), Image.LANCZOS)
            mx = ox + (PANEL_W - img.width) // 2
            my = PAGE[1] - 95 - img.height
            # paste with white -> paper
            arr = np.asarray(img).copy()
            white = (arr > 246).all(2)
            arr[white] = PAPER
            pg.paste(Image.fromarray(arr), (mx, my))
            # red arrows at new parts (+ a thin outline around them on big models)
            prev = imgs[s - 1] if s > 0 else None
            if prev is not None and getattr(H, "HIGHLIGHT", False):
                from PIL import ImageChops, ImageFilter
                a = np.asarray(prev.resize(img.size, Image.LANCZOS), dtype=np.int16)
                b = np.asarray(img, dtype=np.int16)
                mk = Image.fromarray(((np.abs(a - b).sum(2) > 70) * 255).astype("uint8"))
                mk = mk.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(5))
                ring = ImageChops.subtract(mk.filter(ImageFilter.MaxFilter(7)), mk)
                pg.paste((255, 176, 0), (mx, my), ring)
            if prev is not None:
                for (cx, cy, top) in diff_targets(prev, imgs[s]):
                    tip = (mx + cx * sc, my + (top + (cy - top) * 0.35) * sc)
                    red_arrow(d, tip)
            # header: parts box, step number, sub-builds
            y = 40
            if loose:
                pb = parts_box_v2(loose, icons, max_w=PANEL_W - 120)
                pg.paste(pb, (ox + 40, y), pb); y += pb.height + 8
            d.text((ox + 44, y), str(s + 1), fill=INK, font=font(70, True)); y += 92
            sx = ox + 40
            for sig, times in subs_here.items():
                sb = sub_box_v2(subs[sig], sub_parts[sig], icons, times)
                if sx + sb.width > ox + PANEL_W - 20:
                    sx = ox + 40
                pg.paste(sb, (sx, y), sb)
                sx += sb.width + 14
        footer_v2(d, page_no, total_pages)
        pages.append(pg)

    # finished model
    page_no += 1
    pg = Image.new("RGB", PAGE, PAPER)
    d = ImageDraw.Draw(pg)
    for name, box, pos in (("front", (1000, 900), (50, 90)), ("back", (560, 480), None)):
        im = trim(Image.open(os.path.join(WORK, f"full_{name}.png")))
        s2 = min(box[0] / im.width, box[1] / im.height)
        im = im.resize((int(im.width * s2), int(im.height * s2)), Image.LANCZOS)
        p2 = pos or (PAGE[0] - im.width - 50, PAGE[1] - im.height - 110)
        pg.paste(im, p2, im)
    footer_v2(d, page_no, total_pages)
    pages.append(pg)

    # inventory
    cols, cw, ch = 7, 222, 200
    for start in range(0, len(inv_items), per_inv):
        page_no += 1
        pg = Image.new("RGB", PAGE, PAPER)
        d = ImageDraw.Draw(pg)
        for k, ((part, color), q) in enumerate(inv_items[start:start + per_inv]):
            x = 50 + (k % cols) * cw
            y = 40 + (k // cols) * ch
            rounded(d, [x, y, x + cw - 14, y + ch - 14], 12, "white", (170, 170, 170), 2)
            ic = icons[(part, color)].copy()
            ic.thumbnail((cw - 40, ch - 90))
            pg.paste(ic, (x + (cw - 14 - ic.width) // 2, y + 12 + (ch - 100 - ic.height)), ic)
            d.text((x + 12, y + ch - 78), f"{q}x", fill=INK, font=font(26, True))
            d.text((x + 12, y + ch - 44), f"{BL_ID.get(part, part)} · {color}", fill=(80, 80, 80), font=font(14))
        footer_v2(d, page_no, total_pages)
        pages.append(pg)
    pages[0].save(path, save_all=True, append_images=pages[1:], resolution=150)
    return len(pages)



COVER_PHOTO = os.path.join(OUT, "cover_render.png")


def cover_v3(m):
    """Box-art cover from the Blender render (tools/cover_scene.py) + title graphics."""
    from PIL import ImageEnhance, ImageFilter
    import numpy as np
    if not os.path.exists(COVER_PHOTO):
        return cover_v2(m, os.path.join(WORK, "full_front.png"))
    W, Hh = PAGE
    ph = Image.open(COVER_PHOTO).convert("RGB").resize(PAGE, Image.LANCZOS)
    ph = ImageEnhance.Color(ph).enhance(1.18)
    ph = ImageEnhance.Contrast(ph).enhance(1.08)
    # soft vignette
    yy, xx = np.mgrid[0:Hh, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - Hh / 2) / (Hh / 2)) ** 2)
    v = np.clip(1.0 - 0.28 * np.clip(r - 0.55, 0, None) ** 1.6, 0.55, 1)[..., None]
    ph = Image.fromarray((np.asarray(ph) * v).astype("uint8")).convert("RGBA")

    def shadow_text(xy, text, f, fill, stroke, sw, anchor="lm", blur=6, off=(5, 6)):
        lay = Image.new("RGBA", PAGE, (0, 0, 0, 0))
        ImageDraw.Draw(lay).text((xy[0] + off[0], xy[1] + off[1]), text, font=f, fill=(0, 0, 0, 150),
                                 anchor=anchor, stroke_width=sw, stroke_fill=(0, 0, 0, 150))
        ph.alpha_composite(lay.filter(ImageFilter.GaussianBlur(blur)))
        ImageDraw.Draw(ph).text(xy, text, font=f, fill=fill, anchor=anchor, stroke_width=sw, stroke_fill=stroke)

    # badge with drop shadow
    lay = Image.new("RGBA", PAGE, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle([68, 66, 342, 268], radius=24, fill=(0, 0, 0, 140))
    ph.alpha_composite(lay.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(ph)
    d.rounded_rectangle([56, 52, 330, 254], radius=24, fill=(214, 22, 26), outline=(255, 214, 0), width=7)
    d.text((193, 130), "IZZY", fill="white", font=font(86, True), anchor="mm", stroke_width=6,
           stroke_fill=(70, 10, 10))
    d.text((193, 212), "BRICKWORKS", fill=(255, 222, 70), font=font(27, True), anchor="mm")
    shadow_text((372, 112), getattr(H, "TITLE", "MY HOUSE"), font(124, True), "white", (18, 42, 96), 10)
    shadow_text((380, 214), f"{getattr(H, 'SET_NO', 'No. 0001')}  ·  {getattr(H, 'SUBTITLE', 'Brick-built model')}",
                font(34, True), "white", (18, 42, 96), 4)
    # piece count tag
    lay = Image.new("RGBA", PAGE, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle([66, Hh - 158, 346, Hh - 56], radius=20, fill=(0, 0, 0, 130))
    ph.alpha_composite(lay.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(ph)
    d.rounded_rectangle([56, Hh - 170, 336, Hh - 68], radius=20, fill=(255, 205, 40), outline="white", width=5)
    d.text((196, Hh - 119), f"{len(m.pieces)} pcs", fill=(25, 25, 25), font=font(50, True), anchor="mm")
    return ph.convert("RGB")


if __name__ == "__main__":
    main()
