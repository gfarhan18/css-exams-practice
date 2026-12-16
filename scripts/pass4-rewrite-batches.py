#!/usr/bin/env python3
"""Rewrite pass4 batch files: syllabus subpoints + same-domain distractors (answer unchanged)."""
import argparse
import copy
import importlib.util
import json
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "scripts"))

from build_map_001_016 import fix_options  # noqa: E402
from build_map_049_064 import MANUAL_OPTION_OVERRIDES  # noqa: E402
from pms_gk_distractor_fix import _type_of, ensure_unique_options  # noqa: E402

BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
MAP_PATH = os.path.join(HERE, "data/practice/pms-gk-syllabus/maps/map-049-064.json")
PASS4 = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass4")

MUGHAL_POOL = [
    "Babur", "Humayun", "Akbar", "Jahangir", "Shah Jahan", "Aurangzeb",
    "Sher Shah Suri", "Bahadur Shah Zafar",
]
PAK_MINISTER_POOL = [
    "Liaquat Ali Khan", "Sir Sikandar Hayat Khan", "Chaudhry Muhammad Ali",
    "Maulana Zafar Ali Khan", "Sir Abdul Rashid", "Khawaja Nazimuddin",
    "Muhammad Ali Bogra", "Huseyn Shaheed Suhrawardy",
]
TENNIS_POOL = [
    "Rafael Nadal", "Roger Federer", "Pete Sampras", "Björn Borg",
    "Andy Murray", "Carlos Alcaraz", "Jannik Sinner",
]
SMALL_COUNTRY_POOL = [
    "Maldives", "Bahrain", "Brunei", "Comoros", "Djibouti", "Kuwait", "Qatar",
]
MUSLIM_COUNTRY_POOL = SMALL_COUNTRY_POOL + [
    "Pakistan", "Bangladesh", "Malaysia", "Indonesia", "Turkey", "Iran",
    "Afghanistan", "Egypt", "Saudi Arabia", "UAE", "Morocco", "Algeria",
]

JUNK_OPTION = re.compile(
    r"^(left|right|bent|quick response|luminosity|mitochondria|decibels|becquerel|"
    r"cryptography|modem|tungsten|alpha|openai|sophia|artificial general intelligence)$",
    re.I,
)


def load_upgrade():
    spec = importlib.util.spec_from_file_location(
        "upgrade_pms_gk", os.path.join(HERE, "scripts/upgrade-pms-gk-distractors.py")
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_verify():
    spec = importlib.util.spec_from_file_location(
        "verify_pms_gk_pass4", os.path.join(HERE, "scripts/verify-pms-gk-pass4.py")
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def build_classify_pools(questions, up):
    pools = defaultdict(list)
    for q in questions:
        correct = q["options"][q["answer"]]
        cat = up.classify(correct)
        topic = q.get("category") or "General"
        for key in ((topic, cat), ("ALL", cat)):
            pools[key].append(correct)
    for key in pools:
        seen = set()
        uniq = []
        for x in pools[key]:
            k = up.norm(x)
            if k not in seen:
                seen.add(k)
                uniq.append(x)
        pools[key] = uniq
    return pools


def _compat_class(a, b):
    if a == b:
        return True
    if {a, b} <= {"person", "name", "place", "other"}:
        return True
    if {a, b} <= {"numeric", "year", "date"}:
        return True
    return False


VICEROY_POOL = [
    "Lord Curzon", "Lord Minto", "Lord Ripon", "Lord Hardinge", "Lord Chelmsford",
    "Lord Irwin", "Lord Wavell", "Lord Mountbatten", "Lord Linlithgow",
]


def _stem_option_pool(q):
    t = q.get("text") or ""
    m = re.search(r":\s*([^?]+)\?", t)
    if not m:
        return []
    parts = [p.strip() for p in re.split(r",\s*", m.group(1).strip()) if p.strip()]
    return parts if len(parts) >= 4 else []


def _topic_pool(q, up):
    t = (q.get("text") or "").lower()
    ans = q["options"][q["answer"]]
    ac = up.classify(ans)
    cl = ans.strip().lower()

    stem = _stem_option_pool(q)
    if stem:
        return [x for x in stem if x.lower() != cl]

    if "mughal" in t or ("emperor" in t and "lahore" in t):
        return [x for x in MUGHAL_POOL if x.lower() != cl]
    if "law minister" in t and "pakistan" in t:
        return [x for x in PAK_MINISTER_POOL if x.lower() != cl]
    if "grand slam" in t and ac in ("name", "person", "other"):
        return [x for x in TENNIS_POOL if x.lower() != cl]
    if "smallest muslim country" in t or ("muslim country" in t and "area" in t):
        return [x for x in SMALL_COUNTRY_POOL if x.lower() != cl]
    if "country" in t and ac == "place":
        return [x for x in MUSLIM_COUNTRY_POOL if x.lower() != cl]
    if re.search(r"\b(sdg|sustainable development goal)\b", t) and ac == "numeric":
        return ["13", "15", "12", "21", "22", "7", "11", "9"]
    if "barrage" in t or "lloyd" in cl:
        return ["Guddu Barrage", "Taunsa Barrage", "Chashma Barrage", "Jinnah Barrage"]
    if "viceroy" in t:
        return [x for x in VICEROY_POOL if x.lower() != cl]
    if "akhtar hameed" in t:
        return [
            "Rural support programmes and the Aga Khan Rural Support Programme (AKRSP)",
            "Microfinance and poverty-alleviation cooperatives in rural Sindh",
            "The Bangladesh Rural Advancement Committee (BRAC) replication model",
        ]
    return []


def _domain_coherent(q, opts, up):
    ans = q["answer"]
    correct = str(opts[ans]).strip()
    t = (q.get("text") or "").lower()
    cl = correct.lower()

    for L in "ABCD":
        v = str(opts[L]).strip()
        if JUNK_OPTION.match(v):
            return False

    if "country" in t or ("muslim" in t and "area" in t):
        geo_pool = {x.lower() for x in MUSLIM_COUNTRY_POOL}
        for L in "ABCD":
            vl = str(opts[L]).strip().lower()
            if vl not in geo_pool:
                return False

    if "mughal" in t or ("emperor" in t and "lahore" in t):
        mp = {x.lower() for x in MUGHAL_POOL}
        return all(str(opts[L]).strip().lower() in mp for L in "ABCD")

    if "law minister" in t:
        lp = {x.lower() for x in PAK_MINISTER_POOL} | {cl}
        return all(str(opts[L]).strip().lower() in lp for L in "ABCD")

    if "grand slam" in t:
        tp = {x.lower() for x in TENNIS_POOL} | {cl}
        return all(str(opts[L]).strip().lower() in tp for L in "ABCD")

    if "barrage" in t or "lloyd" in t:
        bp = {x.lower() for x in ["Guddu Barrage", "Taunsa Barrage", "Chashma Barrage", "Jinnah Barrage", "Sukkur Barrage"]}
        return all(str(opts[L]).strip().lower() in bp or "barrage" in str(opts[L]).lower() for L in "ABCD")

    if re.search(r"\b(governor|viceroy|chief minister|commissioner)\b", t):
        vp = {x.lower() for x in VICEROY_POOL}
        for L in "ABCD":
            vl = str(opts[L]).strip().lower()
            if vl not in vp and not str(opts[L]).strip().lower().startswith("lord "):
                return False

    stem = _stem_option_pool(q)
    if stem:
        sp = {x.lower() for x in stem}
        if not all(str(opts[L]).strip().lower() in sp for L in "ABCD"):
            return False

    return True


def _options_valid(q, opts, up, verify_mod):
    ans = q["answer"]
    correct = str(opts[ans]).strip()
    if not correct:
        return False
    if not _domain_coherent(q, opts, up):
        return False
    ac = up.classify(correct)
    seen = {up.norm(correct)}
    for L in "ABCD":
        if L == ans:
            continue
        w = str(opts[L]).strip()
        if not w or up.norm(w) in seen:
            return False
        seen.add(up.norm(w))
        if up.overlaps(w, correct):
            return False
        wc = up.classify(w)
        if not _compat_class(ac, wc):
            return False
        if verify_mod.type_mismatch(correct, w):
            if ac in ("numeric", "year", "date") or _type_of(correct) in ("year", "numeric"):
                return False
            if _type_of(correct) != _type_of(w):
                return False
    return True


def _pick_three_wrongs(q, classify_pools, up):
    ans = q["answer"]
    correct = q["options"][ans]
    ac = up.classify(correct)
    key = f"{q['id']}-{q['text'][:48]}"
    topic = q.get("category") or "General"
    wrongs = []

    if ac in ("numeric", "date", "year"):
        wrongs.extend(up.perturb_numeric(correct))

    for p in _topic_pool(q, up):
        if len(wrongs) >= 3:
            break
        if not up.overlaps(p, correct) and up.norm(p) not in {up.norm(w) for w in wrongs}:
            wrongs.append(p)

    pool = [x for x in classify_pools.get((topic, ac), []) + classify_pools.get(("ALL", ac), [])
            if not up.overlaps(x, correct)]
    pool = list(dict.fromkeys(pool))
    for p in up.stable_pick(pool, key, 12):
        if len(wrongs) >= 3:
            break
        if up.norm(p) not in {up.norm(w) for w in wrongs}:
            wrongs.append(p)

    if len(wrongs) < 3:
        for cat in ("phrase", "other", "name", "place"):
            broad = [x for x in classify_pools.get(("ALL", cat), [])
                     if not up.overlaps(x, correct)]
            for p in up.stable_pick(broad, key + cat, 10):
                if len(wrongs) >= 3:
                    break
                wc = up.classify(p)
                if _compat_class(ac, wc) and up.norm(p) not in {up.norm(w) for w in wrongs}:
                    wrongs.append(p)

    return wrongs[:3]


def rewrite_options(q, classify_pools, up, verify_mod, hint_opts=None):
    ans = q["answer"]
    correct = q["options"][ans]
    candidates = []

    stem = _stem_option_pool(q)
    if stem and len(stem) >= 4:
        ordered = stem[:4]
        others = [x for x in ordered if up.norm(x) != up.norm(correct)]
        by_letter = {ans: correct}
        for L, val in zip([x for x in "ABCD" if x != ans], others[:3]):
            by_letter[L] = val
        if len(by_letter) == 4:
            candidates.insert(0, by_letter)

    if hint_opts:
        ho = dict(hint_opts)
        ho[ans] = correct
        candidates.append(ho)

    qfix = copy.deepcopy(q)
    fo, _ = fix_options(qfix)
    candidates.append(fo)

    wrongs = _pick_three_wrongs(q, classify_pools, up)
    if len(wrongs) >= 3:
        built = {ans: correct}
        for L, w in zip([x for x in "ABCD" if x != ans], wrongs[:3]):
            built[L] = w
        candidates.append(built)

    for opts in candidates:
        opts = dict(opts)
        opts[ans] = correct
        q2 = {"options": opts, "answer": ans}
        ensure_unique_options(q2)
        opts = q2["options"]
        opts[ans] = correct
        if _options_valid(q, opts, up, verify_mod):
            return {L: opts[L] for L in "ABCD"}

    if re.search(r"\bviceroy\b", (q.get("text") or "").lower()):
        pool = [correct] + [x for x in VICEROY_POOL if up.norm(x) != up.norm(correct)]
        opts = {ans: correct}
        for L, w in zip([x for x in "ABCD" if x != ans], pool[:3]):
            opts[L] = w
        return {L: opts[L] for L in "ABCD"}

    wrongs = _pick_three_wrongs(q, classify_pools, up)
    opts = {ans: correct}
    for L, w in zip([x for x in "ABCD" if x != ans], (wrongs * 3)[:3]):
        opts[L] = w
    q2 = {"options": opts, "answer": ans}
    ensure_unique_options(q2)
    opts = q2["options"]
    opts[ans] = correct
    return {L: opts[L] for L in "ABCD"}


def rewrite_question(bank_q, item, syllabus_map, classify_pools, up, verify_mod):
    qid = item["id"]
    sp = syllabus_map.get(str(qid)) or syllabus_map.get(qid) or item.get("subpoint", "a.i")

    opts = rewrite_options(bank_q, classify_pools, up, verify_mod, hint_opts=item.get("options"))
    if qid in MANUAL_OPTION_OVERRIDES:
        for k, v in MANUAL_OPTION_OVERRIDES[qid].items():
            if k in "ABCD":
                opts[k] = v
        opts[bank_q["answer"]] = bank_q["options"][bank_q["answer"]]

    if opts[bank_q["answer"]] != bank_q["options"][bank_q["answer"]]:
        sys.exit(f"Q{qid}: correct option text would change")

    out = {"id": qid, "subpoint": sp, "options": opts}
    if item.get("explanation"):
        out["explanation"] = item["explanation"]
    return out


def rewrite_batch(batch_num, bank, syllabus_map, classify_pools, up, verify_mod):
    path = os.path.join(PASS4, f"batch-{batch_num:03d}.json")
    doc = json.load(open(path, encoding="utf-8"))
    doc["items"] = [
        rewrite_question(bank[it["id"]], it, syllabus_map, classify_pools, up, verify_mod)
        for it in doc["items"]
    ]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("batches", type=int, nargs="+", help="batch numbers e.g. 40 41 42")
    args = ap.parse_args()

    questions = json.load(open(BANK, encoding="utf-8"))["questions"]
    bank = {q["id"]: q for q in questions}
    syllabus_map = json.load(open(MAP_PATH, encoding="utf-8"))["map"]
    up = load_upgrade()
    verify_mod = load_verify()
    classify_pools = build_classify_pools(questions, up)

    for bn in args.batches:
        print("rewrote", rewrite_batch(bn, bank, syllabus_map, classify_pools, up, verify_mod))


if __name__ == "__main__":
    main()