"""Check LEGO part + color availability against Rebrickable's free database dump.

Data: the CSV downloads from cdn.rebrickable.com/media/downloads (colors, parts, elements,
inventory_parts, inventories, sets, part_relationships). Pass the folder with RB_DATA=...

A (part, color) pair counts as real if LEGO made it: it has a LEGO element ID, or it came in a set.
We also report how many sets used it and the last year, so we can prefer common, recent ones
(easiest to buy on BrickLink / LEGO Pick a Brick).
"""
import csv, gzip, json, os, sys
from collections import defaultdict

DATA = os.environ.get("RB_DATA", "")
CACHE = os.path.join(os.path.dirname(__file__), "..", ".cache", "rb_index.json")


def _rows(name):
    with gzip.open(os.path.join(DATA, name + ".csv.gz"), "rt", encoding="utf-8") as f:
        yield from csv.DictReader(f)


def build():
    colors = {r["id"]: r["name"] for r in _rows("colors")}
    names = {r["part_num"]: r["name"] for r in _rows("parts")}
    year = {r["set_num"]: int(r["year"]) for r in _rows("sets")}
    inv = {r["id"]: r["set_num"] for r in _rows("inventories")}
    elems = defaultdict(list)
    for r in _rows("elements"):
        elems[(r["part_num"], r["color_id"])].append(r["element_id"])
    sets, last = defaultdict(set), defaultdict(int)
    for r in _rows("inventory_parts"):
        s = inv.get(r["inventory_id"])
        if not s:
            continue
        k = (r["part_num"], r["color_id"])
        sets[k].add(s)
        last[k] = max(last[k], year.get(s, 0))
    alt = defaultdict(set)
    for r in _rows("part_relationships"):
        if r["rel_type"] in ("A", "M"):
            alt[r["child_part_num"]].add(r["parent_part_num"])
            alt[r["parent_part_num"]].add(r["child_part_num"])
    idx = {}
    for k in set(elems) | set(sets):
        idx[f"{k[0]}|{k[1]}"] = [len(sets.get(k, ())), last.get(k, 0), sorted(elems.get(k, []))[-3:]]
    out = dict(colors=colors, names=names, idx=idx, alt={k: sorted(v) for k, v in alt.items()})
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    json.dump(out, open(CACHE, "w"))
    return out


_DB = None


def db():
    global _DB
    if _DB is None:
        _DB = json.load(open(CACHE)) if os.path.exists(CACHE) else build()
    return _DB


def lookup(part, color):
    """-> (rebrickable part id used, n_sets, last_year, element_ids) or None."""
    d = db()
    cands = [part]
    if part[-1].isalpha():
        cands.append(part[:-1])           # LDraw 3040b -> 3040
    for p in list(cands):
        cands += d["alt"].get(p, [])
    for p in cands:                       # exact id first, then suffix-less, then alternates
        v = d["idx"].get(f"{p}|{color}")
        if v:
            return (p, *v)
    return None


if __name__ == "__main__":
    for a in sys.argv[1:]:
        p, c = a.split(":")
        print(a, db()["names"].get(p), lookup(p, c))
