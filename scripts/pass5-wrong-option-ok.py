#!/usr/bin/env python3
"""Check if a proposed wrong option would add a cross-subpoint pool hit."""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")

sys.path.insert(0, os.path.join(HERE, "scripts"))
from pass5_pool_detect import build_correct_index, load_subpoint_map  # noqa: E402


def main():
    if len(sys.argv) != 3:
        print("usage: pass5-wrong-option-ok.py QID 'option text'", file=sys.stderr)
        sys.exit(2)
    qid = int(sys.argv[1])
    text = sys.argv[2].strip().lower()
    qs = json.load(open(BANK, encoding="utf-8"))["questions"]
    sub_map = load_subpoint_map(qs)
    mysp = sub_map[qid]
    idx = build_correct_index(qs, sub_map)
    hits = [(oid, osp) for oid, osp in idx.get(text, []) if oid != qid and osp != mysp]
    if hits:
        print("BAD", hits[:5])
        sys.exit(1)
    print("OK")
    sys.exit(0)


if __name__ == "__main__":
    main()