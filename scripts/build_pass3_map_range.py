#!/usr/bin/env python3
"""Build a pass-3 manual map fragment for a batch ID range."""
import argparse
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from scripts.classify_pms_gk_syllabus import classify_mcq, force_reclassify_axi, spot_fix_overrides
from scripts.pms_gk_distractor_fix import (
    LETTERS,
    _bad_distractor,
    ensure_unique_options,
    fix_distractors,
    needs_fix,
)

MANUAL_MAP = {
    1610: "a.xi",
    1623: "h.i",
    1702: "a.xi",
    1703: "a.xi",
}

TOPIC_RULES = [
    (r"capitals? & currencies|countries, capitals", "a", "xif"),
    (r"nicknames of countries", "a", "xif"),
    (r"world geography:", "a", "xif"),
    (r"world history:|battles that changed|treaties, conventions", "a", "xi"),
    (r"international organisations|international organizations", "a", "iv"),
    (r"international days", "a", "vi"),
    (r"who's who:|great personalities|world leaders", "a", "ix"),
    (r"famous books", "a", "xii"),
    (r"world firsts", "a", "xi"),
    (r"space & astronomy", "b", "i"),
    (r"space missions", "b", "i"),
    (r"earth science:", "d", "i"),
    (r"environment, energy & climate", "d", "ii"),
    (r"inventions, units", "h", "iii"),
    (r"human body", "c", "iv"),
    (r"health & diseases", "c", "v"),
    (r"biotechnology|genetics", "c", "viii"),
    (r"biology: plants", "c", "iii"),
    (r"agriculture, soil", "c", "iii"),
    (r"physics in daily|physics in everyday", "b", "iv"),
    (r"physical sciences:|chemistry in daily|chemistry$", "b", "v"),
    (r"energy, power", "b", "iii"),
    (r"explorers, leaders", "a", "ix"),
]


def _topic(q):
    s = q.get("section") or ""
    parts = [p.strip() for p in s.split("·")]
    return (parts[-1] if parts else s).lower()


def pass3_classify(q):
    qid = q["id"]
    if qid in MANUAL_MAP:
        sec, sub = MANUAL_MAP[qid].split(".", 1)
        return sec, sub

    text = q.get("text") or ""
    tl = text.lower()
    cat = q.get("category") or ""
    topic = _topic(q)

    sec, sub = spot_fix_overrides(q, *force_reclassify_axi(q, *classify_mcq(q)))

    if cat == "Everyday Science":
        for pat, s, p in TOPIC_RULES:
            if re.search(pat, topic):
                return s, p
        return sec, sub

    for pat, s, p in TOPIC_RULES:
        if re.search(pat, topic):
            return s, p

    if cat == "World GK":
        if re.search(r"\b(heliocentric|copernicus|newton|einstein|darwin|pasteur)\b", tl):
            return "h", "i"
        if re.search(
            r"\b(capital of|currency of|official currency|largest city|official language|"
            r"national (?:bird|animal|flower|sport)|smallest country|landlocked|which country|what country)\b",
            tl,
        ):
            return "a", "xif"
        if re.search(r"\b(world war|treaty|pact|revolution|independence was|emancipation|cold war|bastille)\b", tl):
            return "a", "xi"
        if re.search(r"\b(nobel|secretary[- ]general|headquarters|headquartered)\b", tl):
            if "nobel" in tl or "leader" in tl:
                return "a", "ix"
            return "a", "iv"
        if re.search(r"\b(olympics|fifa|literature prize|gitanjali)\b", tl):
            if "literature" in tl or "gitanjali" in tl:
                return "a", "xii"
            return "a", "ix"
        return "a", "xif"

    return sec, sub


CAPITALS = [
    "Canberra", "Ottawa", "Brasília", "Abuja", "Naypyidaw", "Ankara", "Dhaka", "Jakarta",
    "Hanoi", "Bangkok", "Manila", "Seoul", "Beijing", "New Delhi", "Kathmandu", "Colombo",
    "Kabul", "Tehran", "Baghdad", "Riyadh", "Cairo", "Nairobi", "Pretoria", "Berlin",
    "Paris", "Madrid", "Rome", "Warsaw", "Vienna", "Bern", "Oslo", "Stockholm", "Helsinki",
    "Athens", "Lisbon", "Dublin", "London", "Washington, D.C.", "Mexico City", "Buenos Aires",
]
CURRENCIES = [
    "Peso", "Dollar", "Euro", "Franc", "Rupee", "Bolivar", "Yen", "Dinar", "Riyal", "Lira",
    "Ringgit", "Won", "Taka", "Baht", "Pound", "Rand", "Krona", "Dirham",
]
PERSON_POOL = [
    "Nelson Mandela", "Winston Churchill", "Mahatma Gandhi", "Charles de Gaulle",
    "Joseph Stalin", "Mikhail Gorbachev", "Deng Xiaoping", "Gamal Abdel Nasser",
    "Abraham Lincoln", "John F. Kennedy", "Margaret Thatcher", "Nicolaus Copernicus",
    "Galileo Galilei", "Isaac Newton", "Albert Einstein", "Louis Pasteur",
]
ORG_HQ = ["Geneva", "New York", "Paris", "Vienna", "The Hague", "Rome", "Nairobi", "Brussels"]
SUPERPOWER_PAIRS = ["USA and China", "UK and France", "Russia and China", "USA and UK"]
DATE_POOL = ["14 July 1789", "4 July 1776", "14 August 1789", "24 July 1790", "11 November 1918"]

GARBAGE_RE = re.compile(
    r"(alternative [abc]|option [abcd]|^google$|tritium|parasitology|chaunsa|punjabi|gujrat|"
    r"tianwen|marka-e-haq|naqsh-e-faryadi|al-qadr|bent$|atheist$|mercedes$|rodri$|ituri$|"
    r"shubhanshu|bukhari, muslim|muhammad bin ismail|chemical energy|rodrigo paz|136th out of 182)",
    re.I,
)


def stable_pick(pool, key, n, exclude):
    ex = {str(x).lower() for x in exclude}
    pool = [p for p in pool if p.lower() not in ex]
    if not pool:
        return []
    h = int(hashlib.md5(key.encode()).hexdigest(), 16)
    out = []
    for i in range(len(pool) * 3):
        c = pool[(h + i * 7919) % len(pool)]
        if c.lower() not in ex and c not in out:
            out.append(c)
            ex.add(c.lower())
            if len(out) >= n:
                break
    return out


def needs_fix_ext(q):
    if needs_fix(q):
        return True
    ans = q["answer"]
    for L in LETTERS:
        if L == ans:
            continue
        v = str(q.get("options", {}).get(L, ""))
        if GARBAGE_RE.search(v) or v.strip().startswith("Alternative"):
            return True
    return False


def pool_for(q):
    text = (q.get("text") or "").lower()
    topic = _topic(q)
    if "superpower" in text or "cold war" in topic:
        return SUPERPOWER_PAIRS
    if "capital of" in text:
        return CAPITALS
    if "currency" in text:
        return CURRENCIES
    if re.search(r"\b(headquarters|headquartered|hq of)\b", text):
        return ORG_HQ
    if re.search(r"\b(bastille|independence was adopted|revolution began)\b", text):
        return DATE_POOL
    if re.search(r"\b(nobel|president|prime minister|leader|proposed by|theory)\b", text):
        return PERSON_POOL
    if q.get("category") == "Everyday Science" or re.search(r"inventions, units|physics|chemistry|biology", topic):
        return PERSON_POOL + CURRENCIES
    return CURRENCIES + CAPITALS + PERSON_POOL


def fix_options_for_q(q):
    if not needs_fix_ext(q):
        return None
    wq = json.loads(json.dumps(q))
    fix_distractors(wq)
    ans = wq["answer"]
    correct = str(wq["options"][ans]).strip()
    picks = stable_pick(pool_for(wq), str(wq["id"]), 3, [correct])
    pi = 0
    for L in LETTERS:
        if L == ans:
            continue
        v = str(wq["options"][L]).strip()
        if GARBAGE_RE.search(v) or v.startswith("Alternative") or _bad_distractor(wq, L, correct):
            if pi < len(picks):
                wq["options"][L] = picks[pi]
                pi += 1
    ensure_unique_options(wq)
    for L in LETTERS:
        if L == ans:
            continue
        v = str(wq["options"][L]).strip()
        if GARBAGE_RE.search(v) or v.startswith("Alternative"):
            more = stable_pick(pool_for(wq), f"{wq['id']}-x{L}", 1, list(wq["options"].values()))
            if more:
                wq["options"][L] = more[0]
    ensure_unique_options(wq)
    if str(wq["options"][ans]).strip() != correct:
        raise RuntimeError(f"Q{wq['id']}: correct option changed")
    return wq["options"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-batch", type=int, required=True)
    ap.add_argument("--to-batch", type=int, required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    mmap = {}
    opts = {}
    counts = {}

    for b in range(args.from_batch, args.to_batch + 1):
        path = os.path.join(HERE, f"data/practice/pms-gk-syllabus/batches/batch-{b:03d}.json")
        doc = json.load(open(path, encoding="utf-8"))
        for q in doc["questions"]:
            sec, sub = pass3_classify(q)
            code = f"{sec}.{sub}"
            mmap[q["id"]] = code
            counts[code] = counts.get(code, 0) + 1
            orig = dict(q["options"])
            fixed = fix_options_for_q(q)
            if fixed:
                override = {
                    L: fixed[L]
                    for L in LETTERS
                    if str(fixed[L]).strip() != str(orig[L]).strip()
                }
                if override:
                    opts[q["id"]] = override

    out_doc = {
        "map": {str(k): v for k, v in sorted(mmap.items())},
        "options": {str(k): v for k, v in sorted(opts.items())},
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out_doc, f, ensure_ascii=False, indent=1)

    print(f"Wrote {args.out}: {len(mmap)} map entries, {len(opts)} option overrides")
    for code, n in sorted(counts.items(), key=lambda x: (-x[1], x[0])):
        print(f"  {n:4d}  {code}")


if __name__ == "__main__":
    main()