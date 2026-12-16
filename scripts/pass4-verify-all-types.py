#!/usr/bin/env python3
"""List digit/type mismatches across all pass4 batch files."""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASS4 = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass4")
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
WL = os.path.join(PASS4, "type-mismatch-whitelist.json")


def has_digit(s):
    return bool(re.search(r"\d", s or ""))


def main():
    wl = json.load(open(WL, encoding="utf-8")) if os.path.isfile(WL) else {}
    bank = {q["id"]: q for q in json.load(open(BANK, encoding="utf-8"))["questions"]}
    flags = []
    ids = set()
    for path in sorted(glob.glob(os.path.join(PASS4, "batch-*.json"))):
        for it in json.load(open(path, encoding="utf-8"))["items"]:
            qid = it["id"]
            ids.add(qid)
            b = bank[qid]
            ans = b["answer"]
            at = has_digit(it["options"][ans])
            for L in "ABCD":
                if L == ans:
                    continue
                w = it["options"][L]
                wd = has_digit(w)
                key = f"{qid}:{L}"
                if at != wd and str(qid) not in wl and key not in wl:
                    al, wl2 = len(it["options"][ans]), len(w)
                    ratio = max(al, wl2) / max(min(al, wl2), 1)
                    if at != wd or ratio > 4:
                        flags.append((qid, L, at, wd, it["options"][ans][:40], w[:40], b["text"][:50]))
    print(f"IDs in batches: {len(ids)} / 6346")
    print(f"Unwhitelisted mismatches: {len(flags)}")
    for row in flags[:40]:
        print(row)
    if len(ids) < 6346:
        print("INCOMPLETE batches")
        sys.exit(2)
    sys.exit(1 if flags else 0)


if __name__ == "__main__":
    main()