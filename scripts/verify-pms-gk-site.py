#!/usr/bin/env python3
"""Validate shipped PMS GK practice bank JSON (site format)."""
import json, os, re, sys, collections

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")

doc = json.load(open(BANK, encoding="utf-8"))
qs = doc["questions"]
errs, warn = [], []

ids = [q["id"] for q in qs]
if ids != list(range(1, len(qs) + 1)):
    errs.append(f"ids not 1..{len(qs)} contiguous")
if len(qs) != 6346:
    errs.append(f"count {len(qs)} != 6346")

for q in qs:
    t = f"Q{q['id']}"
    o = q.get("options", {})
    if sorted(o.keys()) != list("ABCD"):
        errs.append(f"{t}: bad option keys")
        continue
    vals = [str(v).strip() for v in o.values()]
    if len(set(v.lower() for v in vals)) != 4:
        errs.append(f"{t}: options not unique")
    if q.get("answer") not in o or not vals[list("ABCD").index(q["answer"])]:
        errs.append(f"{t}: answer mismatch")
    ans = vals[list("ABCD").index(q["answer"])].lower()
    for L in "ABCD":
        if L == q["answer"]:
            continue
        xl = o[L].lower()
        if len(ans) > 3 and len(xl) > 3 and (ans in xl or xl in ans):
            warn.append(f"{t}: distractor overlaps answer: {o[L]!r} vs {o[q['answer']]!r}")
    if not q.get("sources"):
        errs.append(f"{t}: missing sources")

print("questions:", len(qs))
print("errors:", len(errs))
for e in errs[:40]:
    print(" ", e)
print("warnings:", len(warn))
for w in warn[:30]:
    print(" ", w)
sys.exit(1 if errs else 0)