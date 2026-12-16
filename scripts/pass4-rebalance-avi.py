#!/usr/bin/env python3
"""
Reassign misfiled a.vi subpoints in pass4 batch JSON (subpoint field only).
Uses strict global-issues patterns; does not change options.
"""
import glob
import json
import os
import re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASS4 = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass4")
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")

GLOBAL = re.compile(
    r"\b(united nations|security council|unesco|unicef|who |nato |climate change|paris agreement|"
    r"kyoto|cop\d+|sdg|sustainable development|non-proliferation|geneva convention|world trade|"
    r"wto |human rights council|refugee crisis|arms control|peacekeeping|international criminal court|"
    r"global warming|brexit|international court of justice|ozone layer|montreal protocol|"
    r"global terrorism index|world population day|international day of|world .{0,12} day)\b",
    re.I,
)

PK = re.compile(r"\bpakistan|pia |sindh |punjab |balochistan|khyber|islamabad|karachi|lahore|ppsc|pms ", re.I)
SCI = re.compile(
    r"\b(element|molecule|atom|cell |species|virus|vaccine|planet|newton|metal conductor|glacier|"
    r"photosynthesis|boils at|melting point|volume of|equation|percentage|algebra)\b",
    re.I,
)
MATH = re.compile(r"\b\d+,\s*\?|lcm|hcf|ratio|probability|mean |median|sequence|AP |GP |\?\s*,\s*\d+", re.I)
ISLAM = re.compile(
    r"\biddah|quran|hadith|prophet|hazrat|ramadan|zakat|hajj|surah|caliph|islamic law|mosque imam\b",
    re.I,
)
COUNTRY = re.compile(
    r"\b(currency of|capital of|president of(?! pakistan)|prime minister of(?! pakistan)|"
    r"official language|nicknamed|largest country|smallest country|bordering \d+ countries)\b",
    re.I,
)
SPORT = re.compile(r"\b(world cup|olympic|cricket|football|tennis|hockey|shot clock|fifa|icc)\b", re.I)
LIT = re.compile(r"\b(book|novel|poem|author of|written by|dawn began|literary)\b", re.I)


def new_code(q):
    t = q["text"]
    tl = t.lower()
    if GLOBAL.search(t):
        return "a.vi"
    if ISLAM.search(t):
        return "k.all"
    if MATH.search(t) or re.search(r"\?\s*,\s*\d", t):
        return "g.i"
    if SCI.search(t):
        return "b.iv"
    if SPORT.search(t):
        return "a.xii"
    if LIT.search(t):
        return "a.xii"
    if COUNTRY.search(t):
        return "a.xi"
    if PK.search(t):
        return "a.i"
    if re.search(r"\b(amendment|article \d|constitution|senate|assembly|minister)\b", tl):
        return "a.xi"
    return "a.xi"


def main():
    bank = {q["id"]: q for q in json.load(open(BANK, encoding="utf-8"))["questions"]}
    changed = 0
    for path in glob.glob(os.path.join(PASS4, "batch-*.json")):
        doc = json.load(open(path, encoding="utf-8"))
        touched = False
        for it in doc["items"]:
            if it.get("subpoint") != "a.vi":
                continue
            nc = new_code(bank[it["id"]])
            if nc != "a.vi":
                it["subpoint"] = nc
                changed += 1
                touched = True
        if touched:
            json.dump(doc, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"Moved {changed} items out of a.vi")


if __name__ == "__main__":
    main()