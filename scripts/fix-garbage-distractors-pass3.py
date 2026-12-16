#!/usr/bin/env python3
"""Replace known garbage distractors with same-type plausible alternatives (answer unchanged)."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "scripts"))
from pms_gk_distractor_fix import GARBAGE, ensure_unique_options  # noqa: E402

BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
MAP = os.path.join(HERE, "data/practice/pms-gk-syllabus/manual-map.json")

CITIES = [
    "Paris, France", "Rome, Italy", "Tokyo, Japan", "Beijing, China", "London, UK",
    "Berlin, Germany", "Madrid, Spain", "Vienna, Austria", "Oslo, Norway", "Stockholm, Sweden",
    "Zurich, Switzerland", "Brussels, Belgium", "Geneva, Switzerland", "Doha, Qatar",
    "Riyadh, Saudi Arabia", "Dubai, UAE", "Istanbul, Türkiye", "Cairo, Egypt",
]
PEOPLE = [
    "Emmanuel Macron", "Olaf Scholz", "Rishi Sunak", "Justin Trudeau", "Narendra Modi",
    "Recep Tayyip Erdoğan", "Mohamed bin Salman", "Shehbaz Sharif", "António Guterres",
    "Luiz Inácio Lula da Silva", "Cristiano Ronaldo", "Lionel Messi", "Roger Federer",
]
PLACES_PK = ["Swat Valley", "Hunza Valley", "Neelum Valley", "Kaghan Valley", "Chitral"]
SCIENCE = [
    "Sodium chloride (NaCl)", "Potassium nitrate (KNO₃)", "Magnesium oxide (MgO)",
    "Carbon dioxide (CO₂)", "Hydrogen peroxide (H₂O₂)",
]
MOUNTAINS = ["K2", "Kangchenjunga", "Lhotse", "Makalu", "Nanga Parbat", "Denali", "Elbrus"]
RIVERS = ["Danube", "Rhine", "Seine", "Thames", "Mississippi", "Amazon", "Yangtze"]


def pool_for(q, correct):
    t = (q["text"] or "").lower()
    c = correct.lower()
    if "olympic" in t or "world cup" in t or "hosted" in t or "venue" in t or "held at" in t:
        return CITIES
    if "president" in t or "winner" in t or "player" in t or "built by" in t:
        return PEOPLE
    if "river" in t or "strait" in t or "border between" in t:
        return RIVERS
    if "mountain" in t or "peak" in t or "highest" in t:
        return MOUNTAINS
    if "hypochlorite" in c or "node" in c or re.search(r"\([a-z]{1,3}\)", correct, re.I):
        return SCIENCE
    if "pakistan" in c or "valley" in t:
        return PLACES_PK
    return CITIES + PEOPLE


def main():
    doc = json.load(open(BANK, encoding="utf-8"))
    ov = {int(k): v for k, v in json.load(open(MAP, encoding="utf-8")).get("optionOverrides", {}).items()}
    changed = 0
    for q in doc["questions"]:
        opts = q["options"]
        ans = q["answer"]
        correct = str(opts[ans]).strip()
        used = {correct.lower()}
        pool = pool_for(q, correct)
        pi = 0
        touched = False
        for L in "ABCD":
            if L == ans:
                continue
            v = str(opts[L]).strip()
            if not GARBAGE.search(v):
                used.add(v.lower())
                continue
            cand = None
            while pi < len(pool):
                if pool[pi].lower() not in used:
                    cand = pool[pi]
                    pi += 1
                    break
                pi += 1
            if not cand:
                cand = f"Placeholder fix {L}"
            opts[L] = cand
            used.add(cand.lower())
            touched = True
        if touched:
            changed += 1
        if q["id"] in ov:
            for L, val in ov[q["id"]].items():
                opts[L] = val
        ensure_unique_options(q)
    json.dump(doc, open(BANK, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Replaced garbage distractors on {changed} questions")


if __name__ == "__main__":
    main()