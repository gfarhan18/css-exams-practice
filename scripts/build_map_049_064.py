#!/usr/bin/env python3
"""Pass 3 manual map for batches 049–064 (ids 4801–6346)."""
import copy
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "scripts"))

from classify_pms_gk_syllabus import (  # noqa: E402
    _match_rules,
    _is_axi_eligible,
    classify_mcq,
    force_reclassify_axi,
    spot_fix_overrides,
    DOMAIN_RULES,
    SCIENCE_RULES,
    FOOD_RULES,
)
from pms_gk_distractor_fix import (  # noqa: E402
    GARBAGE,
    _bad_distractor,
    _same_type_family,
    _type_of,
    ensure_unique_options,
    needs_fix,
)

BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
BATCH_DIR = os.path.join(HERE, "data/practice/pms-gk-syllabus/batches")
OUT = os.path.join(HERE, "data/practice/pms-gk-syllabus/maps/map-049-064.json")

# Explicit overrides (manual review)
ID_OVERRIDES = {
    4813: "c.v",  # WBCs / disease immunity
    4814: "b.v",  # colloid chemistry
    4876: "h.iii",  # radiation dosimeter
    4899: "a.ix",  # Khalil Gibran — literary personality, not Islamiat stem
    5470: "a.v",  # JF-17 export deal — foreign/defence relations
    5483: "a.i",  # Bangladesh election (recent CA)
    5856: "a.i",  # Pakistani barrages / water infrastructure
    6105: "h.iii",  # SI / specific gravity unit
    6183: "b.iv",  # optical fibre physics
}

MANUAL_OPTION_OVERRIDES = {
    4804: {"A": "22 Muslim seats", "C": "18 Muslim seats"},
    4810: {"B": "Mickey Mickey", "C": "Grant Flower"},  # replaced below in post
    4866: {"A": "Lord Wavell", "B": "Clement Attlee", "D": "Sir Stafford Cripps"},
    4898: {"A": "Security Council", "D": "Economic and Social Council"},
    5579: {"A": "Chenab and Ravi", "D": "Sutlej and Beas"},
    5817: {"A": "Nawaz Sharif", "B": "Ghulam Ishaq Khan", "D": "Zia-ul-Haq"},
    5842: {"A": "Lower the stakes", "C": "Fold one's hand", "D": "Call the bluff"},
    6135: {"A": "Al-Razi (Rhazes)", "C": "Ibn Sina (Avicenna)", "D": "Al-Kindi"},
    6205: {"A": "Mahmud of Ghor", "B": "Aurangzeb", "C": "Babur"},
}

# Fix botched 4810 from draft
MANUAL_OPTION_OVERRIDES[4810] = {
    "B": "Grant Flower",
    "C": "Waqar Younis",
}


def _code(sec, sub):
    return f"{sec}.{sub}"


def _load_batches():
    qs = []
    for n in range(49, 65):
        path = os.path.join(BATCH_DIR, f"batch-{n:03d}.json")
        qs.extend(json.load(open(path, encoding="utf-8"))["questions"])
    return qs


def _build_answer_pools():
    doc = json.load(open(BANK, encoding="utf-8"))
    pools = {}
    for q in doc["questions"]:
        ans = q["options"].get(q["answer"], "")
        t = _type_of(str(ans))
        pools.setdefault(t, []).append(str(ans).strip())
    return pools


def _is_islam_stem(text: str) -> bool:
    tl = text.lower()
    if re.search(r"gibran|khalil.*prophet", tl):
        return False
    if re.search(r"booker|novel|autobiography|poet|ghazal|nazm", tl):
        return False
    return bool(
        re.search(
            r"\b(quran|surah|hadith|sunnah|prophet\s*ﷺ|ramadan|hajj|zakat|"
            r"ghazwa|masjid|caliph|umayyad|abbasid|sahaba|companion|martyred in|"
            r"bilal|hamza|usman|umar|abu bakr|khilafat movement)\b",
            tl,
        )
        or ("prophet" in tl and "sent to" in tl)
        or re.search(r"hazrat\s+\w+", tl)
    )


def _is_urdu_lit(text: str) -> bool:
    tl = text.lower()
    if re.search(r"[\u0600-\u06FF]", text):
        return True
    return bool(
        re.search(
            r"\b(urdu poet|urdu novel|urdu prose|mirza ghalib|iqbal|faiz|"
            r"faraz|intizar hussain|bano qudsia|manto|ghazal|nazm|sahib-e-diwan)\b",
            tl,
        )
        or ("novel " in tl and " is by" in tl)
        or ("play " in tl and " is by" in tl)
    )


def _is_english_lang(text: str) -> bool:
    tl = text.lower()
    return bool(
        re.search(
            r"\b(synonym|antonym|means\?|idiom|one[- ]word|grammar|"
            r"preposition|punctuation|part[s]? of speech)\b",
            tl,
        )
        or re.search(r"'[^']+' means", text)
        or ("latin" in tl and "translation" in tl)
    )


def _is_computer(text: str) -> bool:
    tl = text.lower()
    return bool(
        re.search(
            r"\b(computer|ms word|excel|powerpoint|spreadsheet|software|hardware|"
            r"cpu|ram|rom|algorithm|internet|wifi|usb|plug and play|shortcut|"
            r"operating system|database|html|http)\b",
            tl,
        )
    )


def manual_classify(q):
    if q["id"] in ID_OVERRIDES:
        return ID_OVERRIDES[q["id"]]

    text = q.get("text") or ""
    tl = text.lower()
    cur = _code(q["syllabusSection"], q["syllabusSubPoint"])

    sec, sub = classify_mcq(q)
    sec, sub = spot_fix_overrides(q, sec, sub)
    sec, sub = force_reclassify_axi(q, sec, sub)
    auto = _code(sec, sub)

    if _is_english_lang(text):
        return "i.all"
    if _is_urdu_lit(text):
        return "j.all"
    if _is_islam_stem(text):
        return "k.all"

    for rules in (DOMAIN_RULES, SCIENCE_RULES, FOOD_RULES):
        r = _match_rules(text, rules)
        if r:
            return _code(r[0], r[1])

    if re.search(r"\b(invented|discovered by|father of chemistry)\b", tl):
        return "h.ii"
    if cur.startswith("h.") and re.search(r"\b(invented|discovered)\b", tl):
        return "h.ii"

    if _is_computer(text):
        if re.search(r"\b(word|excel|powerpoint|spreadsheet|shortcut)\b", tl):
            return "f.ii"
        return "f.i"

    if _is_axi_eligible(text) or re.search(
        r"\b(constitution|amendment \d+|article \d+|muslim league|partition|"
        r"3 june plan|rowlatt|simla deputation|poona pact|gandhi.{0,12}irwin|"
        r"viceroy|war of independence|battle of|treaty of|objectives resolution|"
        r"liaquat.*assassin|direct action day)\b",
        tl,
        re.I,
    ):
        return "a.xi"

    # Recent / Pakistan policy CA stays in a.i when in a.xi with date cues
    if cur == "a.xi" and re.search(r"\b(202[3-9]|referendum|general election was held)\b", tl):
        if "bangladesh" in tl or "musharraf" in tl:
            return cur  # handled by ID_OVERRIDES

    return auto if auto else cur


def smart_fix_distractors(q, pools):
    if q["id"] in MANUAL_OPTION_OVERRIDES:
        opts = dict(q["options"])
        for k, v in MANUAL_OPTION_OVERRIDES[q["id"]].items():
            opts[k] = v
        q["options"] = opts
        ensure_unique_options(q)
        return True

    if not needs_fix(q):
        return False

    opts = dict(q["options"])
    ans = q["answer"]
    correct = str(opts[ans]).strip()
    at = _type_of(correct)
    pool = [p for p in pools.get(at, []) if p.lower() != correct.lower()]
    pool.sort(key=lambda p: abs(len(p) - len(correct)))

    used = {correct.lower()}
    pi = 0
    changed = False
    for letter in "ABCD":
        if letter == ans:
            continue
        v = str(opts[letter]).strip()
        bad = (
            GARBAGE.search(v)
            or re.search(r"alternative [abc]", v, re.I)
            or v.lower() in ("option b", "option x")
        )
        if bad or not _same_type_family(at, _type_of(v)):
            cand = None
            while pi < len(pool):
                if pool[pi].lower() not in used:
                    cand = pool[pi]
                    pi += 1
                    break
                pi += 1
            if cand:
                opts[letter] = cand
                used.add(cand.lower())
                changed = True
    if changed:
        q["options"] = opts
        ensure_unique_options(q)
    return changed


def validate_options(q):
    ans = q["answer"]
    opts = q["options"]
    if ans not in opts or not str(opts[ans]).strip():
        raise SystemExit(f"Q{q['id']}: missing correct option")
    seen = {}
    for L, v in opts.items():
        k = str(v).strip().lower()
        if L != ans and k == str(opts[ans]).strip().lower():
            raise SystemExit(f"Q{q['id']}: duplicate of correct answer on {L}")


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    pools = _build_answer_pools()
    qs = _load_batches()
    mmap = {}
    opt_overrides = {}
    reclass = 0
    dist_fixed = 0

    for q in qs:
        qwork = copy.deepcopy(q)
        new_code = manual_classify(qwork)
        old_code = _code(q["syllabusSection"], q["syllabusSubPoint"])
        if new_code != old_code:
            reclass += 1
        mmap[q["id"]] = new_code

        if smart_fix_distractors(qwork, pools):
            dist_fixed += 1

        # Always record options if changed from batch export
        if qwork["options"] != q["options"]:
            opt_overrides[q["id"]] = dict(qwork["options"])

        validate_options(qwork)

    # Second pass: fix any remaining bad distractors
    for q in qs:
        qid = q["id"]
        if qid in opt_overrides:
            qw = {"id": qid, "answer": q["answer"], "text": q["text"], "options": opt_overrides[qid]}
        else:
            qw = copy.deepcopy(q)
        if needs_fix(qw) and qid not in MANUAL_OPTION_OVERRIDES:
            if smart_fix_distractors(qw, pools):
                opt_overrides[qid] = dict(qw["options"])
                dist_fixed += 1
            if needs_fix(qw):
                raise SystemExit(f"Q{qid} still has bad distractors: {qw['options']}")

    doc = {
        "version": 3,
        "batches": "049-064",
        "idRange": [qs[0]["id"], qs[-1]["id"]],
        "total": len(mmap),
        "reclassified": reclass,
        "optionOverrides": len(opt_overrides),
        "map": mmap,
        "options": opt_overrides,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print(
        f"Wrote {OUT}: {len(mmap)} codes, {reclass} reclassified, "
        f"{len(opt_overrides)} option overrides"
    )


if __name__ == "__main__":
    main()