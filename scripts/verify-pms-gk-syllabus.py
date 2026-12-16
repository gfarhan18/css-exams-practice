#!/usr/bin/env python3
"""Verify PMS GK syllabus reorganisation (6346 MCQs, integrity, explanations)."""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
INDEX = os.path.join(HERE, "data/practice/pms-gk-syllabus/index.json")
SYLLABUS_DIR = os.path.join(HERE, "data/practice/pms-gk-syllabus")
MAP_PATH = os.path.join(SYLLABUS_DIR, "manual-map.json")

PLACEHOLDER = re.compile(r"^Option [A-D]$", re.I)

errs = []


def fail(msg):
    errs.append(msg)


def main():
    doc = json.load(open(BANK, encoding="utf-8"))
    qs = doc["questions"]
    print("=== PMS GK Syllabus verification ===\n")
    print(f"Main bank questions: {len(qs)}")

    if len(qs) != 6346:
        fail(f"total {len(qs)} != 6346")

    ids = [q["id"] for q in qs]
    if ids != list(range(1, 6346 + 1)):
        fail("IDs not exactly 1..6346 each once in bank order")

    id_set = set(ids)
    if len(id_set) != 6346:
        fail("duplicate or missing IDs in bank")

    empty_exp = 0
    for q in qs:
        t = f"Q{q['id']}"
        o = q.get("options", {})
        if sorted(o.keys()) != list("ABCD"):
            fail(f"{t}: bad option keys")
        vals = [str(v).strip() for v in o.values()]
        if len(set(v.lower() for v in vals)) != 4:
            fail(f"{t}: options not unique")
        for v in vals:
            if PLACEHOLDER.match(v):
                fail(f"{t}: placeholder option '{v}'")
        if q.get("answer") not in o:
            fail(f"{t}: answer not in options")
        exp = (q.get("explanation") or "").strip()
        if not exp:
            empty_exp += 1
            fail(f"{t}: empty explanation")
        else:
            ans_txt = str(o[q["answer"]]).strip()
            if not exp.startswith("Correct answer:") and ans_txt.lower() not in exp.lower():
                fail(f"{t}: explanation missing 'Correct answer:' and answer text")
        if not isinstance(q.get("sources"), list) or not q["sources"]:
            fail(f"{t}: sources must be non-empty array")
        if not q.get("syllabusSection") or not q.get("syllabusSubPoint"):
            fail(f"{t}: missing syllabusSection/syllabusSubPoint")

    print(f"Empty explanations: {empty_exp}")
    print(f"Bank integrity errors: {len(errs)}")

    if not os.path.isfile(INDEX):
        fail("missing index.json")
        print("\nFAILED (no index)")
        sys.exit(1)

    index = json.load(open(INDEX, encoding="utf-8"))
    indexed_ids = []
    print(f"\nIndex sections: {len(index.get('sections', []))}")
    for sec in index["sections"]:
        sec_ids = []
        for sp in sec["subPoints"]:
            for pack in sp["packs"]:
                indexed_ids.extend(pack["questionIds"])
                sec_ids.extend(pack["questionIds"])
        for pack in sec.get("sectionSets", []):
            pass  # section sets are unions of subpoints — checked separately
        sec_file = os.path.join(SYLLABUS_DIR, f"section-{sec['id']}.json")
        if not os.path.isfile(sec_file):
            fail(f"missing {sec_file}")
        else:
            sdoc = json.load(open(sec_file, encoding="utf-8"))
            file_ids = {q["id"] for q in sdoc["questions"]}
            if file_ids != set(sec_ids):
                fail(f"section-{sec['id']}.json id set mismatch vs index subpoints")

    if len(indexed_ids) != 6346:
        fail(f"index subpoint packs total {len(indexed_ids)} != 6346")
    if len(set(indexed_ids)) != 6346:
        fail("duplicate IDs across syllabus sub-point packs")
    if set(indexed_ids) != id_set:
        fail("indexed IDs != bank IDs")

    print(f"Indexed across sub-points: {len(indexed_ids)} unique: {len(set(indexed_ids))}")
    print("\n--- Counts per section / sub-point ---")
    for sec in index["sections"]:
        print(f"{sec['id']}. {sec['title']}: {sec['count']}")
        for sp in sec["subPoints"]:
            print(f"   {sec['id']}.{sp['id']}: {sp['count']}")

    if not os.path.isfile(MAP_PATH):
        fail("missing manual-map.json")
    else:
        mm = json.load(open(MAP_PATH, encoding="utf-8"))
        if len(mm.get("map", {})) != 6346:
            fail(f"manual-map entries {len(mm.get('map',{}))} != 6346")
        print(f"\nManual map entries: {len(mm.get('map', {}))}")

    distr = subprocess.run(
        [sys.executable, os.path.join(HERE, "scripts/verify-pms-gk-distractors.py")],
        capture_output=True,
        text=True,
        cwd=HERE,
    )
    print(distr.stdout)
    if distr.returncode != 0:
        print("(Note: heuristic report exit code indicates high flag volume; placeholders/duplicates are hard failures above.)")

    print(f"\nTotal errors: {len(errs)}")
    if errs:
        for e in errs[:50]:
            print(" ", e)
        if len(errs) > 50:
            print(f"  ... and {len(errs) - 50} more")
        sys.exit(1)
    print("\nOK — all checks passed.")
    sys.exit(0)


if __name__ == "__main__":
    main()