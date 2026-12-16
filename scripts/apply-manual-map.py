#!/usr/bin/env python3
"""Apply manual-map.json to bank (classification + option overrides)."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
MAP_PATH = os.path.join(HERE, "data/practice/pms-gk-syllabus/manual-map.json")


def parse_code(code):
    if "." not in code:
        sys.exit(f"bad code {code}")
    sec, sub = code.split(".", 1)
    return sec, sub


def main():
    mdoc = json.load(open(MAP_PATH, encoding="utf-8"))
    mmap = {int(k): v for k, v in mdoc["map"].items()}
    overrides = {int(k): v for k, v in mdoc.get("optionOverrides", {}).items()}
    if len(mmap) != 6346:
        sys.exit(f"map has {len(mmap)} entries, need 6346")
    doc = json.load(open(BANK, encoding="utf-8"))
    for q in doc["questions"]:
        qid = q["id"]
        code = mmap.get(qid)
        if not code:
            sys.exit(f"missing map for {qid}")
        sec, sub = parse_code(code)
        q["syllabusSection"] = sec
        q["syllabusSubPoint"] = sub
        if qid in overrides:
            o = overrides[qid]
            ans = q["answer"]
            for L in "ABCD":
                if L in o:
                    q["options"][L] = o[L]
            if ans not in q["options"] or not q["options"][ans]:
                sys.exit(f"Q{qid}: override broke answer")
    with open(BANK, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print("Applied manual map to bank")


if __name__ == "__main__":
    main()