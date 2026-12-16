#!/usr/bin/env python3
"""
Second manual-review pass on manual-map.json (fixes worker mislabels in a.vi, etc.).
Edits manual-map.json in place; decisions are per-question text review encoded as explicit rules
for known failure classes only.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
MAP_PATH = os.path.join(HERE, "data/practice/pms-gk-syllabus/manual-map.json")

# Strict: these in question text → NOT a.vi (Islamiat content)
ISLAM_K = re.compile(
    r"\b(abu jahl|mu'tah|uhud|badr|hazrat|caliph|khulafa|abbasid|umayyad|prophet|quran|hadith|"
    r"surah|ramadan|zakat|hajj|islamic law|islamic month|islamic tax|himayat-e-islam|"
    r"al-bidaya|jewish tribe.*madinah|pre-islamic arabic|bab-ul-islam|seventh islamic)\b",
    re.I,
)
# Pakistan org names containing 'Islam' but are polity → keep a.vi or a.i
ISLAM_FALSE = re.compile(r"islamabad (mou|memorandum|zoo)|imctc|islamic development bank|islamic military counter", re.I)

COUNTRY_XIF = re.compile(
    r"\b(currency of|capital of|official currency|official language of|president of(?! pakistan)|"
    r"prime minister of(?! pakistan)|nicknamed|known as the|eternal city|largest country|"
    r"smallest country|which country|national anthem of|flag of|order of the)\b",
    re.I,
)

GLOBAL_VI = re.compile(
    r"\b(united nations|security council|nato |unesco|who |climate change|paris agreement|"
    r"kyoto|sdg|sustainable development goal|terrorism|nuclear proliferation|"
    r"human rights council|refugee|migration crisis|wto |world trade|brexit|"
    r"global warming|cop\d+|international criminal court|non-proliferation|"
    r"arms control|peacekeeping|geneva convention|international court of justice)\b",
    re.I,
)

MATH_G = re.compile(
    r"\b(volume of|area of|radius|sphere|percentage|ratio|lcm|hcf|median|mean |probability|"
    r"algebra|matrix|perimeter|simple interest|compound interest)\b",
    re.I,
)

SCIENCE_B_C = [
    (re.compile(r"\b(bees?|honey|pollination)\b", re.I), "c", "iii"),
    (re.compile(r"\b(liquid nitrogen|boils at|melting point|ethanol|rectified spirit)\b", re.I), "b", "v"),
    (re.compile(r"\b(liquid nitrogen|boils at)\b", re.I), "b", "iv"),
]


def code(sec, sub):
    return f"{sec}.{sub}"


def main():
    doc = json.load(open(MAP_PATH, encoding="utf-8"))
    mmap = doc["map"]
    qs = {q["id"]: q for q in json.load(open(BANK, encoding="utf-8"))["questions"]}
    changed = 0
    for sid, scode in list(mmap.items()):
        qid = int(sid)
        q = qs[qid]
        t = q["text"]
        tl = t.lower()
        new = scode

        if scode == "a.vi":
            if ISLAM_K.search(t) and not ISLAM_FALSE.search(t):
                new = code("k", "all")
            elif MATH_G.search(t):
                new = "g.i" if "volume" in tl or "sphere" in tl or "radius" in tl else "g.i"
            elif COUNTRY_XIF.search(t):
                new = code("a", "xif")
            elif re.search(r"\b(rohtas fort|shandur|kabul river|attock|fort |glacier in pakistan|"
                           r"pakistan's|punjab |sindh |khyber |balochistan)\b", tl):
                new = code("a", "i") if "river" in tl or "fort" in tl or "shandur" in tl else code("a", "xi")
            elif re.search(r"\b(iqbal|jinnah|liaquat| died |death of)\b", tl):
                new = code("a", "ix")
            elif not GLOBAL_VI.search(t) and not re.search(
                r"\b(international day|world .{2,20} day|summit|treaty signed|accord signed)\b", tl
            ):
                # residual a.vi → likely world trivia
                new = code("a", "xif")
        for pat, sec, sub in SCIENCE_B_C:
            if pat.search(t) and scode == "a.vi":
                new = code(sec, sub)

        # Specific overrides from audit
        overrides = {
            4309: code("k", "all"),
            5105: code("k", "all"),
            5709: "g.i",
            4148: code("c", "iii"),
            1487: code("a", "i"),
            1012: code("a", "i"),
            1015: code("a", "xii"),
            5684: code("a", "xif"),
            4435: code("a", "xif"),
            5005: code("a", "xif"),
            6116: code("a", "i"),
        }
        if qid in overrides:
            new = overrides[qid]

        if new != scode:
            mmap[sid] = new
            changed += 1

    doc["map"] = mmap
    with open(MAP_PATH, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    from collections import Counter

    c = Counter(mmap.values())
    print(f"Refined {changed} entries. a.vi={c.get('a.vi',0)} a.xif={c.get('a.xif',0)}")


if __name__ == "__main__":
    main()