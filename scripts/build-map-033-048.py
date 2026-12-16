#!/usr/bin/env python3
"""Build manual map for PMS GK syllabus batches 033–048 (pass 3)."""
import copy
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "scripts"))

from classify_pms_gk_syllabus import (  # noqa: E402
    classify_mcq,
    spot_fix_overrides,
    force_reclassify_axi,
    _text,
    _tl,
    _cat,
    _topic,
)
from pms_gk_distractor_fix import (  # noqa: E402
    GARBAGE,
    _bad_distractor,
    _type_of,
    ensure_unique_options,
    fix_distractors,
    needs_fix,
)
import importlib.util

_upgrade_spec = importlib.util.spec_from_file_location(
    "upgrade_pms_gk_distractors",
    os.path.join(HERE, "scripts", "upgrade-pms-gk-distractors.py"),
)
_upgrade = importlib.util.module_from_spec(_upgrade_spec)
_upgrade_spec.loader.exec_module(_upgrade)
classify = _upgrade.classify
overlaps = _upgrade.overlaps
perturb_numeric = _upgrade.perturb_numeric
stable_pick = _upgrade.stable_pick

BATCH_DIR = os.path.join(HERE, "data/practice/pms-gk-syllabus/batches")
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
OUT = os.path.join(HERE, "data/practice/pms-gk-syllabus/maps/map-033-048.json")

# Pass-3 overrides: question id -> syllabus code (section.subpoint)
# Manual distractor overrides (wrong letters only; answer unchanged)
OPTION_OVERRIDES = {
    3455: {
        "A": "Pioneering experiments on quark confinement and asymptotic freedom in nuclear physics",
        "B": "Breakthrough observations of gravitational waves from merging neutron stars and black holes",
        "C": "Landmark discoveries of superconductivity in twisted bilayer graphene and related materials",
    },
    3490: {
        "A": "Encrypting sensitive files at rest using AES-256 on a corporate file server",
        "B": "Scanning network ports with automated tools to map vulnerable services on a LAN",
        "C": "Creating offline backups of critical data on encrypted removable storage media",
    },
    3513: {
        "A": "VR fully replaces the real environment; AR only adds small text labels on a phone screen",
        "C": "Both VR and AR describe the exact same headset feature with no practical distinction",
        "D": "VR is limited to video games while AR is limited to turn-by-turn driving navigation maps",
    },
    3569: {
        "A": "Sending large volumes of unsolicited commercial email to random addresses (spamming)",
        "B": "Running automated password-guessing tools against a login page (brute-force attack)",
        "D": "Installing a keylogger that records everything typed and sends it to an attacker",
    },
    4368: {
        "A": "A saying reported only from a Companion with no link back to divine revelation or the Prophet ﷺ",
        "C": "A saying whose wording and meaning are both attributed solely to the Prophet ﷺ, not to Allah",
        "D": "A legal ruling inferred by analogy (qiyas) without any supporting Quranic or prophetic text",
    },
    4374: {
        "B": "Ancient Greece (Athens), where a similar racket game was played and later revived as an Olympic sport",
        "C": "Imperial China (Beijing), where shuttlecock games spread along Silk Road trade routes eastward",
        "D": "Tokugawa Japan (Edo), where a codified indoor racket sport developed during the Meiji modernization",
    },
}

ID_OVERRIDES = {
    3284: "d.iii",  # UNESCO biosphere reserve
    3516: "f.iv",  # 5G mobile networks (telecom)
    3563: "f.vii",  # Bitcoin creator
    3632: "k.all",
    3634: "k.all",
    3643: "k.all",
    3688: "k.all",  # Fatimids / Cairo
    3712: "k.all",
    3722: "k.all",
    3725: "k.all",
    3726: "k.all",
    3727: "k.all",
    3728: "k.all",
    3729: "k.all",
    3730: "k.all",
    3731: "k.all",
    3732: "k.all",
    3737: "k.all",
    3739: "k.all",
    3740: "k.all",
    3745: "k.all",
    3761: "k.all",
    3791: "j.all",
    3804: "i.all",
    3812: "i.all",
    3828: "i.all",
    3829: "i.all",
    3830: "i.all",
    3831: "i.all",
    3840: "i.all",
    3844: "c.iv",
    3847: "i.all",
    3849: "c.v",
    3928: "j.all",
    3973: "b.i",
    3978: "h.i",
    3981: "h.i",
    3982: "b.i",
    4057: "a.iii",  # OIC FMs — Muslim world (unchanged)
    4099: "c.v",
    4127: "a.xii",
    4130: "a.ix",
    4133: "a.xii",
    4176: "a.xii",
    4181: "a.xi",
    4208: "k.all",
    4222: "a.ix",
    4226: "a.xi",
    4241: "b.iv",  # industrial refrigerant gas — physical science
    4275: "a.xi",
    4282: "a.xi",
    4308: "k.all",
    4310: "k.all",
    4362: "k.all",
    4396: "a.ix",
    4403: "c.ii",
    4477: "a.ix",
    4523: "k.all",
    4577: "a.ix",
    4606: "j.all",
    4648: "f.i",
    4656: "f.i",
    4679: "k.all",
    4731: "c.v",
    4759: "k.all",
    4761: "k.all",
    4777: "a.iv",  # UN peacekeeping — correct a.iv
    4790: "a.xi",
    4798: "a.xi",
}


def fixed_classify_mcq(q):
    """classify_mcq without the false-positive ``who `` → a.iv rule."""
    text = _text(q)
    tl = _tl(q)
    cat = _cat(q)
    topic = _topic(q)

    from classify_pms_gk_syllabus import (  # noqa: E402
        DOMAIN_RULES,
        SCIENCE_RULES,
        FOOD_RULES,
        CA_RULES,
        _match_rules,
        _is_math,
        _is_axi_eligible,
    )

    if _is_math(text):
        r = _match_rules(text, DOMAIN_RULES)
        if r and r[0] == "g":
            return r
        if any(x in tl for x in ("median", "mode", "probability", "statistics")):
            return "g", "iii"
        if any(x in tl for x in ("speed", "distance", "train", " age ")):
            return "g", "ii"
        return "g", "i"

    for rules in (DOMAIN_RULES, SCIENCE_RULES, FOOD_RULES):
        r = _match_rules(text, rules)
        if r:
            return r

    # CA rules with WHO fix (use word boundary WHO, not "who ")
    ca_fixed = [
        (pat, sec, sub)
        for pat, sec, sub in CA_RULES
        if "who " not in pat.lower()
    ]
    ca_fixed.append(
        (
            r"\b(WHO|World Health Organization)\b",
            "a",
            "iv",
        )
    )
    r = _match_rules(text, ca_fixed)
    if r:
        return r

    if cat == "Islamiat":
        return "k", "all"
    if cat == "Urdu & English":
        if "urdu" in topic and "english" not in topic.split()[0:1]:
            return "j", "all"
        return "i", "all"
    if cat == "Computer & AI":
        return ("f", "v") if "ai" in topic else ("f", "i")
    if cat == "General (Inventions, Units)":
        return ("h", "iii") if "unit" in topic or "instrument" in tl else ("h", "ii")
    if cat == "Everyday Science":
        r = _match_rules(text, SCIENCE_RULES)
        return r if r else ("b", "iv")
    if cat == "Geography":
        return ("d", "i")
    if cat == "Pakistan Affairs":
        if "constitution" in topic or "article" in tl:
            return "a", "i"
        if "foreign" in topic or "kashmir" in tl:
            return "a", "vii"
        return "a", "xi"

    if _is_axi_eligible(text):
        return "a", "xi"

    if cat == "World GK":
        return ("a", "xi") if _is_axi_eligible(text) else ("a", "vi")
    if cat == "Current Affairs":
        if _is_axi_eligible(text):
            return "a", "xi"
        return "a", "i"
    if cat == "PMS/PPSC Past Papers":
        if _is_axi_eligible(text):
            return "a", "xi"
        return "a", "vi"

    if _is_axi_eligible(text):
        return "a", "xi"
    return "a", "vi"


def manual_code(q):
    qid = q["id"]
    if qid in ID_OVERRIDES:
        code = ID_OVERRIDES[qid]
        sec, sub = code.split(".", 1)
        return sec, sub

    sec, sub = fixed_classify_mcq(q)
    sec, sub = spot_fix_overrides(q, sec, sub)
    sec, sub = force_reclassify_axi(q, sec, sub)

    t = _tl(q)
    cat = _cat(q)

    # Drain science/computer from a.vi when category is past papers
    if sec == "a" and sub == "vi":
        if re.search(r"\b(vitamin|enzyme|enzymes are|electronic copy|generation computers)\b", t):
            sci = fixed_classify_mcq(q)
            if not sci[0] == "a":
                return sci
        if cat == "Islamiat" or re.search(
            r"\b(prophet|surah|quranic|caliph|ummah|hadith|hazrat)\b", t, re.I
        ):
            return "k", "all"

    # Prominent Pakistani / global figures miscast as a.iv via old WHO bug
    if sec == "a" and sub == "iv":
        if not re.search(
            r"\b(united nations|un general assembly|unesco|world bank|ib rd|nato|saarc|sco summit|asean|ecowas|oic|peacekeeping|secretary[- ]general of (?:saarc|un))\b",
            t,
            re.I,
        ):
            if re.search(r"\b(cricketer|weightlift|karate|boxing|olympic|world cup)\b", t):
                return "a", "xii"
            if re.search(r"\b(poet|ghazal|urdu|prose|humorist)\b", t):
                return "j", "all"
            if cat == "Islamiat":
                return "k", "all"
            if cat == "Urdu & English":
                return "i", "all"
            if cat == "General (Inventions, Units)":
                return "h", "i"

    return sec, sub


def load_batches():
    questions = []
    for b in range(33, 49):
        path = os.path.join(BATCH_DIR, f"batch-{b:03d}.json")
        doc = json.load(open(path, encoding="utf-8"))
        questions.extend(doc["questions"])
    return questions


def build_answer_pools():
    from collections import defaultdict

    doc = json.load(open(BANK, encoding="utf-8"))
    pools = defaultdict(list)
    for q in doc["questions"]:
        correct = q["options"][q["answer"]]
        cat = classify(correct)
        pools[(q.get("category") or "General", cat)].append(correct)
        pools[("ALL", cat)].append(correct)
    return pools


GENERIC_PHRASE = [
    "National Health Policy",
    "Digital Pakistan Initiative",
    "Prime Minister's Youth Programme",
    "Pakistan Bureau of Statistics",
    "State Bank of Pakistan",
    "Planning Commission of Pakistan",
    "National Database and Registration Authority",
    "Securities and Exchange Commission of Pakistan",
    "Higher Education Commission",
    "Pakistan Software Export Board",
    "National Vocational and Technical Training Commission",
    "Alternative funding scheme",
]


def _pick_replacement(q, pools, L, correct, used_lower, key):
    ac = classify(correct)
    topic = q.get("category") or "General"
    question = q["text"]
    tl = question.lower()

    if ac in ("numeric", "date", "year"):
        for p in perturb_numeric(correct):
            if p.lower() not in used_lower and not overlaps(p, correct):
                return p

    if "currency of" in tl or "official currency" in tl:
        cur_pool = [
            "Peso", "Dollar", "Euro", "Franc", "Rupee", "Yen", "Dinar", "Riyal", "Lira",
        ]
        for p in stable_pick(cur_pool, key, 9):
            if p.lower() not in used_lower and p.lower() not in correct.lower():
                return p

    if "lake" in tl or "river" in tl or "desert" in tl or "peak" in tl or "glacier" in tl:
        geo_pool = [
            x
            for x in pools.get(("Geography", "name"), [])
            + pools.get(("Geography", "place"), [])
            + pools.get(("ALL", "name"), [])
            + pools.get(("ALL", "place"), [])
            if not overlaps(x, correct)
        ]
        geo_pool = list(dict.fromkeys(geo_pool))
        for p in stable_pick(geo_pool, key, 12):
            if p.lower() not in used_lower:
                return p

    pool = [
        x
        for x in pools.get((topic, ac), []) + pools.get(("ALL", ac), [])
        if not overlaps(x, correct) and norm(x) != norm(question) and x.lower() not in used_lower
    ]
    pool = list(dict.fromkeys(pool))
    for p in stable_pick(pool, key, 6):
        return p

    broad = [
        x
        for x in pools.get((topic, "phrase"), [])
        + pools.get((topic, "other"), [])
        + pools.get(("ALL", "phrase"), [])
        if not overlaps(x, correct) and x.lower() not in used_lower
    ]
    broad = list(dict.fromkeys(broad))
    for p in stable_pick(broad, key + "b", 10):
        return p

    for p in stable_pick(GENERIC_PHRASE, key + "c", 8):
        if p.lower() not in used_lower and not overlaps(p, correct):
            return p
    return None


def manual_fix_options(q, pools):
    """Return dict of wrong-letter overrides, or None."""
    if q["id"] in OPTION_OVERRIDES:
        ov = {L: v for L, v in OPTION_OVERRIDES[q["id"]].items() if L != q["answer"]}
        merged = dict(q["options"])
        merged.update(ov)
        if len({str(merged[L]).strip().lower() for L in "ABCD"}) == 4:
            return ov
    if not needs_fix(q):
        return None
    ans = q["answer"]
    wq = copy.deepcopy(q)
    override = {}

    for _pass in range(4):
        if not needs_fix(wq):
            break
        correct = str(wq["options"][ans]).strip()
        used = {str(wq["options"][L]).strip().lower() for L in "ABCD"}
        for L in "ABCD":
            if L == ans:
                continue
            cur = str(wq["options"][L]).strip()
            if not _bad_distractor(wq, L, correct) and not GARBAGE.search(cur):
                if "alternative " not in cur.lower():
                    continue
            repl = _pick_replacement(wq, pools, L, correct, used, f"map33-{q['id']}-{L}-{_pass}")
            if repl:
                wq["options"][L] = repl
                override[L] = repl
                used.add(repl.lower())

    ensure_unique_options(wq)
    for L in "ABCD":
        if L != ans and wq["options"][L] != q["options"][L]:
            override[L] = wq["options"][L]

    if not override:
        return None

    merged = dict(q["options"])
    merged.update(override)
    if len({str(merged[L]).strip().lower() for L in "ABCD"}) < 4:
        return None
    if not merged.get(ans):
        return None
    return override


def norm(s):
    return re.sub(r"\s+", " ", str(s).strip().lower())


def main():
    questions = load_batches()
    assert len(questions) == 1600, len(questions)

    pools = build_answer_pools()
    mmap = {}
    opts = {}
    changes = []
    opt_changes = []
    opt_unresolved = []

    for q in questions:
        sec, sub = manual_code(q)
        code = f"{sec}.{sub}"
        mmap[q["id"]] = code

        cur = f"{q.get('syllabusSection')}.{q.get('syllabusSubPoint')}"
        if cur != code:
            changes.append((q["id"], cur, code, q["text"][:60]))

        override = manual_fix_options(q, pools)
        if override:
            opts[q["id"]] = override
            opt_changes.append(q["id"])
        elif needs_fix(q):
            opt_unresolved.append(q["id"])

    doc = {
        "batches": "033-048",
        "count": len(mmap),
        "map": {str(k): v for k, v in sorted(mmap.items())},
        "options": {str(k): v for k, v in sorted(opts.items())},
        "notes": (
            "Pass 3 manual map: fixes false a.iv from classifier 'who ' token; "
            "Islamiat/Urdu/science reclasifications; distractor overrides only."
        ),
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)

    print(f"Wrote {OUT}")
    print(f"Classification changes: {len(changes)}")
    print(f"Option override questions: {len(opt_changes)}")
    print(f"needs_fix still unresolved: {len(opt_unresolved)}")
    for row in changes[:30]:
        print(" ", row)
    if len(changes) > 30:
        print(f"  ... and {len(changes) - 30} more")

    # Validate overrides preserve answers
    for q in questions:
        qid = q["id"]
        if qid not in opts:
            continue
        ans = q["answer"]
        merged = dict(q["options"])
        merged.update(opts[qid])
        if not merged.get(ans) or not str(merged[ans]).strip():
            sys.exit(f"Q{qid}: option override broke answer")


if __name__ == "__main__":
    main()