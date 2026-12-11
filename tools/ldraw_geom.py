"""Read LDraw part geometry (bounding boxes) from the installed LDraw library."""
import os
import functools
import numpy as np

LIB = os.environ.get("LDRAW_DIR", "/usr/share/ldraw")
DIRS = ["parts", "p", "parts/s", "p/48", "p/8", "models"]


def find(name):
    name = name.replace("\\", "/").lower()
    for d in DIRS:
        for cand in (os.path.join(LIB, d, name),):
            if os.path.exists(cand):
                return cand
    # case-insensitive fallback
    for d in DIRS:
        base = os.path.join(LIB, d)
        sub = os.path.dirname(name)
        fn = os.path.basename(name)
        dd = os.path.join(base, sub)
        if os.path.isdir(dd):
            for f in os.listdir(dd):
                if f.lower() == fn:
                    return os.path.join(dd, f)
    return None


@functools.lru_cache(maxsize=None)
def points(name):
    """All triangle/quad vertices of a part, in the part's own coordinates (N x 3)."""
    path = find(name)
    if not path:
        raise FileNotFoundError(name)
    out = []
    for line in open(path, encoding="utf-8", errors="ignore"):
        t = line.split()
        if not t:
            continue
        if t[0] == "1" and len(t) >= 15:
            x, y, z = map(float, t[2:5])
            m = np.array(list(map(float, t[5:14]))).reshape(3, 3)
            sub = " ".join(t[14:])
            try:
                p = points(sub)
            except FileNotFoundError:
                continue
            if len(p):
                out.append(p @ m.T + np.array([x, y, z]))
        elif t[0] in ("3", "4"):
            n = int(t[0])
            v = np.array(list(map(float, t[2:2 + 3 * n]))).reshape(n, 3)
            out.append(v)
    return np.vstack(out) if out else np.zeros((0, 3))


def bbox(name):
    p = points(name)
    return p.min(0), p.max(0)


def title(name):
    return open(find(name), encoding="utf-8", errors="ignore").readline()[2:].strip()


if __name__ == "__main__":
    import sys
    for n in sys.argv[1:]:
        lo, hi = bbox(n + ".dat")
        print(f"{n:8s} {title(n + '.dat')[:45]:45s} min {lo.round(1)} max {hi.round(1)}")
