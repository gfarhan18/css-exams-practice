#!/usr/bin/env python3
"""Merge map-*.json fragments into manual-map.json."""
import glob
import json
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP_DIR = os.path.join(HERE, "data/practice/pms-gk-syllabus/maps")
OUT = os.path.join(HERE, "data/practice/pms-gk-syllabus/manual-map.json")


def main():
    merged = {}
    opts = {}
    for path in sorted(glob.glob(os.path.join(MAP_DIR, "map-*.json"))):
        doc = json.load(open(path, encoding="utf-8"))
        merged.update({int(k): v for k, v in doc.get("map", {}).items()})
        for k, v in doc.get("options", {}).items():
            opts[int(k)] = v
    out = {"version": 3, "total": len(merged), "map": merged, "optionOverrides": opts}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"Merged {len(merged)} mappings, {len(opts)} option overrides -> {OUT}")


if __name__ == "__main__":
    main()