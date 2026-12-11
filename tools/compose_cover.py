"""Blend the cover passes from tools/cover_scene3.py: sharp model + soft-focus background.

python3 tools/compose_cover.py <base>   (reads <base>_fg.png, <base>_bg.png, <base>_mist.png, writes <base>.png)
"""
import sys

import numpy as np
from PIL import Image, ImageFilter

base = sys.argv[1]
fg = np.asarray(Image.open(base + "_fg.png").convert("RGB"), dtype=np.float32)
fg_img = Image.open(base + "_fg.png").convert("RGB")
bg = np.asarray(Image.open(base + "_bg.png").convert("RGB").resize(fg_img.size, Image.BICUBIC)
                .filter(ImageFilter.GaussianBlur(1.5)), dtype=np.float32)
mist = Image.open(base + "_mist.png").convert("L").resize(fg_img.size, Image.BILINEAR)
# mist 0 = 0.3 m, 255 = 6.3 m.  Sharp up to ~1.5 m (the model and the pavement it sits on), soft after ~3 m
d = np.asarray(mist.filter(ImageFilter.GaussianBlur(3)), dtype=np.float32) / 255
# the mist pass is saved through the sRGB view transform: undo it to get linear distance
d = np.where(d <= 0.04045, d / 12.92, ((d + 0.055) / 1.055) ** 2.4) * 6.0 + 0.3
w = np.clip((d - 1.5) / 1.5, 0, 1)[..., None]
w = w * w * (3 - 2 * w)
out = fg * (1 - w) + bg * w
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(base + ".png")
print("wrote", base + ".png")
