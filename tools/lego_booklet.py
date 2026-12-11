"""LEGO-style building booklet (PDF) from a brick list + build steps."""
from collections import defaultdict
from PIL import Image, ImageDraw, ImageFont

import lego_render as R

PAGE = (1650, 1275)            # letter landscape @150 dpi
CALLOUT_BG = (214, 234, 248)
CALLOUT_EDGE = (120, 160, 200)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def f(sz, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, sz)


def flatten(img, bg=(255, 255, 255)):
    out = Image.new("RGB", img.size, bg)
    out.paste(img, mask=img.split()[3])
    return out


def part_icon(w, d, color, colors, px=150):
    b = [dict(i=0, j=0, k=0, w=max(w, d), d=min(w, d), color=color)]
    img, _, _ = R.render(b, colors, cam=R.Camera(-35, 32), size=(px * 2, px * 2), scale=px * 0.38)
    return R.crop(img, 4)


def plan_map(layer_bricks, below_cells, n=16, cell=22, colors=None, new=()):
    """Small top-down position map: grid, layer below grey, new bricks in color."""
    W = n * cell + 40
    im = Image.new("RGB", (W, W + 18), "white")
    d = ImageDraw.Draw(im)
    ox, oy = 26, 6
    for (i, j) in below_cells:
        d.rectangle([ox + i * cell, oy + (n - 1 - j) * cell, ox + (i + 1) * cell, oy + (n - j) * cell], fill=(225, 225, 225))
    for x in range(n + 1):
        d.line([ox + x * cell, oy, ox + x * cell, oy + n * cell], fill=(200, 200, 200))
        d.line([ox, oy + x * cell, ox + n * cell, oy + x * cell], fill=(200, 200, 200))
    for b in layer_bricks:
        rgb = R._hex(colors[b["color"]])
        d.rectangle([ox + b["i"] * cell + 1, oy + (n - b["j"] - b["d"]) * cell + 1,
                     ox + (b["i"] + b["w"]) * cell - 1, oy + (n - b["j"]) * cell - 1],
                    fill=rgb, outline=(40, 40, 40), width=2)
    small = f(12)
    letters = "ABCDEFGHIJKLMNOP"
    for x in range(n):
        d.text((ox + x * cell + cell / 2, oy + n * cell + 2), str(x + 1), fill=(90, 90, 90), font=small, anchor="ma")
        d.text((ox - 4, oy + (n - 1 - x) * cell + cell / 2), letters[x], fill=(90, 90, 90), font=small, anchor="rm")
    return im


def callout(parts, colors, max_w=1000):
    """parts: dict (w,d,color)->qty. Returns callout box image."""
    icons = []
    for (w, d, c), q in sorted(parts.items(), key=lambda kv: (kv[0][2], -kv[0][0] * kv[0][1])):
        ic = part_icon(w, d, c, colors, px=70)
        icons.append((ic, f"{q}x"))
    pad, gap = 18, 26
    rows, row, x, h = [], [], 0, 0
    for ic, t in icons:
        cw = ic.width + gap
        if row and x + cw > max_w:
            rows.append((row, h)); row, x, h = [], 0, 0
        row.append((ic, t)); x += cw; h = max(h, ic.height + 34)
    if row:
        rows.append((row, h))
    W = min(max_w, max(sum(ic.width + gap for ic, _ in r) for r, _ in rows)) + 2 * pad
    H = sum(h for _, h in rows) + 2 * pad
    box = Image.new("RGB", (W, H), CALLOUT_BG)
    d = ImageDraw.Draw(box)
    d.rectangle([0, 0, W - 1, H - 1], outline=CALLOUT_EDGE, width=3)
    y = pad
    for r, h in rows:
        x = pad
        for ic, t in r:
            box.paste(flatten(ic, CALLOUT_BG), (x, y + h - 34 - ic.height))
            d.text((x, y + h - 30), t, fill=(0, 0, 0), font=f(24, True))
            x += ic.width + gap
        y += h
    return box


def parts_of(ids, bricks):
    t = defaultdict(int)
    for n in ids:
        b = bricks[n]
        t[(max(b["w"], b["d"]), min(b["w"], b["d"]), b["color"])] += 1
    return t


def build(bricks, steps, colors, base, title, subtitle, inventory_rows, path, n=16):
    """bricks: dicts with i,j,k,w,d,color. steps: list of (layer, main_ids, hang_ids)."""
    pages = []
    full, sc_full, ce_full = R.render(bricks, colors, cam=R.Camera(-35, 28), size=(1000, 1150), base=base)

    # ---- cover ----
    cover = Image.new("RGB", PAGE, (24, 70, 50))
    d = ImageDraw.Draw(cover)
    d.rectangle([0, PAGE[1] - 170, PAGE[0], PAGE[1]], fill=(242, 205, 55))
    im = R.crop(full)
    cover.paste(flatten(im, (24, 70, 50)), (PAGE[0] - im.width - 120, (PAGE[1] - 170 - im.height) // 2))
    d.text((90, 150), title, fill="white", font=f(120, True))
    d.text((95, 300), subtitle, fill=(230, 240, 235), font=f(36))
    total = sum(q for *_, q in inventory_rows)
    d.text((95, PAGE[1] - 125), f"{total} pieces", fill=(20, 20, 20), font=f(56, True))
    d.text((520, PAGE[1] - 110), "Brick-built desk model · original design", fill=(20, 20, 20), font=f(32))
    pages.append(cover)

    page_no = 1
    step_no = 0
    placed = []
    cells_by_layer = defaultdict(set)

    def new_page():
        p = Image.new("RGB", PAGE, "white")
        return p, ImageDraw.Draw(p)

    def footer(d):
        nonlocal page_no
        page_no += 1
        d.text((PAGE[0] - 60, PAGE[1] - 60), str(page_no), fill=(0, 0, 0), font=f(30, True), anchor="ra")

    for (k, main, hang) in steps:
        for kind, ids in (("main", main), ("hang", hang)):
            if not ids:
                continue
            step_no += 1
            placed += ids
            for nn in ids:
                b = bricks[nn]
                for i in range(b["i"], b["i"] + b["w"]):
                    for j in range(b["j"], b["j"] + b["d"]):
                        cells_by_layer[b["k"]].add((i, j))
            p, d = new_page()
            sub = [bricks[x] for x in placed]
            idx = {x: m for m, x in enumerate(placed)}
            if kind == "main":
                cam = R.Camera(-35, 38)
                img, _, _ = R.render(sub, colors, cam=cam, size=(1150, 1000), base=base)
            else:
                cam = R.Camera(-35, -22)
                img, _, _ = R.render(sub, colors, cam=cam, size=(1150, 1000), base=None,
                                     arrows=[idx[x] for x in ids])
                d.text((60, PAGE[1] - 110), "Seen from below: press these bricks up into place.",
                       fill=(200, 30, 30), font=f(30, True))
            img = R.crop(img, 20)
            img.thumbnail((PAGE[0] - 420 - 440, PAGE[1] - 120))
            p.paste(flatten(img), (420 + (PAGE[0] - 420 - 440 - img.width) // 2, max(60, (PAGE[1] - img.height) // 2)))
            co = callout(parts_of(ids, bricks), colors)
            p.paste(co, (60, 50))
            d.text((60, 50 + co.height + 15), str(step_no), fill=(0, 0, 0), font=f(96, True))
            # position map (helps for exact placement)
            if kind == "main":
                lay = [bricks[x] for x in ids]
                mp = plan_map(lay, cells_by_layer.get(k - 1, set()) if k > 0 else set(), n=n, colors=colors)
                label = f"Layer {k + 1} · front ↓"
            else:
                lay = [bricks[x] for x in ids]
                mp = plan_map(lay, set(), n=n, colors=colors)
                layers = sorted({bricks[x]["k"] + 1 for x in ids})
                label = "Layer " + ", ".join(map(str, layers)) + " · front ↓"
            p.paste(mp, (PAGE[0] - mp.width - 40, PAGE[1] - mp.height - 90))
            d.rectangle([PAGE[0] - mp.width - 46, PAGE[1] - mp.height - 96, PAGE[0] - 34, PAGE[1] - 84],
                        outline=(180, 180, 180), width=2)
            d.text((PAGE[0] - mp.width - 40, PAGE[1] - mp.height - 130), label, fill=(80, 80, 80), font=f(22))
            footer(d)
            pages.append(p)

    # ---- finished ----
    p, d = new_page()
    im = R.crop(full)
    p.paste(flatten(im), ((PAGE[0] - im.width) // 2, (PAGE[1] - im.height) // 2))
    back, _, _ = R.render(bricks, colors, cam=R.Camera(145, 28), size=(500, 600), base=base)
    back = R.crop(back)
    p.paste(flatten(back), (PAGE[0] - back.width - 60, PAGE[1] - back.height - 100))
    footer(d)
    pages.append(p)

    # ---- inventory ----
    items = [(R.crop(part_icon(w, dd, c, colors, px=80)), q, part, c) for (part, w, dd, c, q) in inventory_rows]
    per_row, cw, ch = 6, 250, 210
    rows_per_page = 5
    for start in range(0, len(items), per_row * rows_per_page):
        p, d = new_page()
        d.text((60, 40), "Parts list", fill=(0, 0, 0), font=f(48, True))
        for m, (ic, q, part, c) in enumerate(items[start:start + per_row * rows_per_page]):
            x = 60 + (m % per_row) * cw
            y = 130 + (m // per_row) * ch
            d.rectangle([x, y, x + cw - 15, y + ch - 15], fill=(245, 245, 245))
            p.paste(flatten(ic, (245, 245, 245)), (x + (cw - 15 - ic.width) // 2, y + 10))
            d.text((x + 12, y + ch - 85), f"{q}x", fill=(0, 0, 0), font=f(30, True))
            d.text((x + 12, y + ch - 50), f"#{part}  {c}", fill=(60, 60, 60), font=f(17))
        footer(d)
        pages.append(p)

    pages[0].save(path, save_all=True, append_images=pages[1:], resolution=150)
    return len(pages)
