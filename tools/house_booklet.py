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
import house_model as H  # noqa: E402
import ldraw_geom as G   # noqa: E402

OUT = os.path.abspath(H.OUT)
WORK = os.path.join(OUT, "_render")
PAGE = (1650, 1275)
BLUE = (209, 230, 245)
SUB_BG = (255, 248, 222)
SUB_EDGE = (214, 190, 120)
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
MAX_PER_STEP = 10
CAM = ("30", "-35")
BL_ID = {"3040b": "3040", "3044b": "3044", "3048b": "3048", "60616a": "60616", "3062b": "3062b"}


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
            cs = m.pieces[n]["cells"]
            ci = sum(c[0] for c in cs) / len(cs)
            cj = sum(c[1] for c in cs) / len(cs)
            return (math.atan2(cj - 10, ci - 16) + math.pi * 0.75) % (2 * math.pi)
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
def leocad(ldr, png, w, h, angles=CAM, extra=()):
    cmd = ["xvfb-run", "-a", "-s", "-screen 0 2000x1600x24", "leocad", "-l", G.LIB, "-i", png,
           "-w", str(w), "-h", str(h), "-ss", "6", "--aa-samples", "8", "--line-width", "2",
           "--camera-angles", angles[0], angles[1], "--orthographic", *extra, ldr]
    subprocess.run(cmd, check=True, capture_output=True)


def ldr_line(p):
    x, y, z = p["pos"]
    return (f"1 {H.COLORS[p['color']][0]} {x:g} {y:g} {z:g} " + " ".join(f"{v:g}" for v in p["rot"])
            + f" {p['part']}.dat")


def trim(img, pad=6):
    """Crop white background and make it transparent."""
    img = img.convert("RGBA")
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


def render_all(m, steps, attached):
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK)
    # cumulative steps
    lines = ["0 Izzy's House", "0 Name: house.ldr", "0 Author: tools/house_booklet.py", ""]
    for st in steps:
        for n in st:
            lines.append(ldr_line(m.pieces[n]))
            for a in attached[n]:
                lines.append(ldr_line(m.pieces[a]))
        lines.append("0 STEP")
    open(os.path.join(OUT, "house.ldr"), "w").write("\n".join(lines) + "\n")
    leocad(os.path.join(OUT, "house.ldr"), os.path.join(WORK, "step.png"), 1800, 1400,
           extra=("-f", "1", "-t", str(len(steps))))
    shots = sorted(glob.glob(os.path.join(WORK, "step*.png")))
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


def write_lists(m):
    inv = Counter((p["part"], p["color"]) for p in m.pieces)
    rows = sorted(inv.items(), key=lambda kv: (kv[0][1], kv[0][0]))
    import csv
    with open(os.path.join(OUT, "parts_list.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Part #", "Part", "Color", "Qty", "BrickLink part", "BrickLink color id"])
        for (part, color), q in rows:
            w.writerow([part, G.title(part + ".dat"), color, q, BL_ID.get(part, part), H.COLORS[color][1]])
    items = [f"  <ITEM><ITEMTYPE>P</ITEMTYPE><ITEMID>{BL_ID.get(part, part)}</ITEMID>"
             f"<COLOR>{H.COLORS[color][1]}</COLOR><MINQTY>{q}</MINQTY></ITEM>" for (part, color), q in rows]
    open(os.path.join(OUT, "bricklink_wanted_list.xml"), "w").write("<INVENTORY>\n" + "\n".join(items) + "\n</INVENTORY>\n")
    return rows


def main():
    m, left, _ = H.build()
    probs, comps = H.check(m)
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
    pages = build_pdf(m, steps, attached, shots, icons, subs, os.path.join(OUT, "izzy_house_instructions.pdf"))
    rows = write_lists(m)
    for name in ("front", "back"):
        im = trim(Image.open(os.path.join(WORK, f"full_{name}.png")))
        bg = Image.new("RGB", im.size, "white"); bg.paste(im, mask=im)
        bg.save(os.path.join(OUT, f"preview_{name}.png"))
    print(f"pieces {len(m.pieces)}  steps {len(steps)}  pages {pages}  part types {len(rows)}")


if __name__ == "__main__":
    main()
