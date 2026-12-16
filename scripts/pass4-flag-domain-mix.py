#!/usr/bin/env python3
"""Read-only heuristic: flag likely cross-domain option mixes in pass4 batches."""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASS4 = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass4")
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")

TAGS = {
    "science": re.compile(
        r"crispr|framework|molecular|hypochlorite|photosynthesis|qubit|°c|dna|rna|enzyme|"
        r"electron|proton|mitochond|bacteri|virus|vaccine|orbit|planet|newton|hooke",
        re.I,
    ),
    "consortium": re.compile(r"consortium|corporation-led|bidder|privatization", re.I),
    "geo": re.compile(r"river|fort|pass|glacier|capital of|currency of|mountain", re.I),
    "person": re.compile(r"hazrat|allama|president|prime minister|born in|died on", re.I),
    "money": re.compile(r"rs\.|trillion|billion|million people", re.I),
}


def tag_option(s):
    hits = [k for k, p in TAGS.items() if p.search(s or "")]
    return hits[0] if len(hits) == 1 else ("mixed" if len(hits) > 1 else "other")


def main():
    bank = {q["id"]: q for q in json.load(open(BANK, encoding="utf-8"))["questions"]}
    flags = []
    for path in sorted(glob.glob(os.path.join(PASS4, "batch-*.json"))):
        doc = json.load(open(path, encoding="utf-8"))
        for it in doc.get("items", []):
            tags = {tag_option(it["options"][L]) for L in "ABCD"}
            if len(tags) > 2 and "other" not in tags:
                flags.append((path, it["id"], tags, bank[it["id"]]["text"][:60]))
            elif "science" in tags and ("consortium" in tags or "money" in tags):
                flags.append((path, it["id"], tags, bank[it["id"]]["text"][:60]))
    for row in flags:
        print(row[1], row[2], row[3], os.path.basename(row[0]))
    print(f"\nTotal flagged: {len(flags)}")
    return len(flags)


if __name__ == "__main__":
    sys.exit(0 if main() < 500 else 1)