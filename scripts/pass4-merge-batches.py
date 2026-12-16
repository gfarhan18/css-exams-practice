#!/usr/bin/env python3
"""
Merge hand-authored pass4 batch JSON files into the bank. Does not generate content.
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
PASS4 = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass4")
COMBINED = os.path.join(PASS4, "pass4-combined.json")


def parse_subpoint(code):
    if code.count(".") != 1:
        sys.exit(f"bad subpoint code {code}")
    return code.split(".", 1)


def main():
    paths = sorted(glob.glob(os.path.join(PASS4, "batch-*.json")))
    if not paths:
        sys.exit("no pass4 batch files")
    bank = {q["id"]: q for q in json.load(open(BANK, encoding="utf-8"))["questions"]}
    combined = {"map": {}, "options": {}, "explanations": {}}
    seen_batches = set()
    for path in paths:
        base = os.path.basename(path)
        if not re.match(r"batch-\d{3}\.json$", base):
            continue
        doc = json.load(open(path, encoding="utf-8"))
        bn = doc.get("batch")
        if bn in seen_batches:
            sys.exit(f"duplicate batch number {bn}")
        seen_batches.add(bn)
        items = doc.get("items")
        if not isinstance(items, list):
            sys.exit(f"{base}: missing items array")
        for it in items:
            qid = it["id"]
            if str(qid) in combined["map"] or qid in combined["map"]:
                sys.exit(f"duplicate id {qid}")
            sp = it["subpoint"]
            sec, sub = parse_subpoint(sp)
            opts = it["options"]
            if sorted(opts.keys()) != list("ABCD"):
                sys.exit(f"Q{qid}: options must be A-D")
            bq = bank[qid]
            ans = bq["answer"]
            if opts[ans] != bq["options"][ans]:
                sys.exit(
                    f"Q{qid}: correct option {ans} changed "
                    f"bank={bq['options'][ans]!r} batch={opts[ans]!r}"
                )
            combined["map"][str(qid)] = sp
            combined["options"][str(qid)] = opts
            if it.get("explanation"):
                combined["explanations"][str(qid)] = it["explanation"]

    n = len(combined["map"])
    os.makedirs(PASS4, exist_ok=True)
    with open(COMBINED, "w", encoding="utf-8") as f:
        json.dump(combined, f, ensure_ascii=False, indent=1)
    print(f"Merged {len(paths)} batch files, {n} items → {COMBINED}")
    if n != 6346:
        print(f"WARNING: expected 6346 items, have {n}")


if __name__ == "__main__":
    main()