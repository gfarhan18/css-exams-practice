#!/usr/bin/env python3
"""Apply hand-authored pass5 fix JSON files into pass4 batch-*.json items."""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
PASS4 = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass4")
FIX_DIR = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass5/applied-fixes")


def load_fixes():
    fixes = {}
    paths = sorted(glob.glob(os.path.join(FIX_DIR, "*.json")))
    paths += sorted(glob.glob(os.path.join(FIX_DIR, "fix-rem-*.json")))
    paths = sorted(set(paths))
    type_path = os.path.join(FIX_DIR, "fix-type.json")
    if type_path in paths:
        paths.remove(type_path)
        paths.append(type_path)
    for path in paths:
        doc = json.load(open(path, encoding="utf-8"))
        for it in doc.get("items", []):
            fixes[it["id"]] = it
    return fixes


def main():
    fixes = load_fixes()
    if not fixes:
        print("no fixes found")
        sys.exit(0)
    bank = {q["id"]: q for q in json.load(open(BANK, encoding="utf-8"))["questions"]}
    by_batch = {}
    for path in sorted(glob.glob(os.path.join(PASS4, "batch-*.json"))):
        doc = json.load(open(path, encoding="utf-8"))
        for i, it in enumerate(doc.get("items", [])):
            if it["id"] in fixes:
                fx = fixes[it["id"]]
                ans = bank[it["id"]]["answer"]
                opts = fx["options"]
                if sorted(opts.keys()) != list("ABCD"):
                    sys.exit(f"Q{it['id']}: bad option keys")
                if opts[ans] != bank[it["id"]]["options"][ans]:
                    sys.exit(f"Q{it['id']}: correct text changed")
                it["options"] = dict(opts)
                if fx.get("subpoint"):
                    it["subpoint"] = fx["subpoint"]
                if fx.get("explanation"):
                    it["explanation"] = fx["explanation"]
                by_batch.setdefault(path, 0)
                by_batch[path] += 1
        if path in by_batch:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(doc, f, ensure_ascii=False, indent=2)
    print(f"Applied {len(fixes)} fixes across {len(by_batch)} batch files")
    for p, n in sorted(by_batch.items()):
        print(f"  {os.path.basename(p)}: {n}")


if __name__ == "__main__":
    main()