#!/usr/bin/env python3
"""Pass 3 manual-style classification + distractor fixes for batches 001–016."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BATCH_DIR = os.path.join(HERE, "data/practice/pms-gk-syllabus/batches")
OUT = os.path.join(HERE, "data/practice/pms-gk-syllabus/maps/map-001-016.json")

sys.path.insert(0, os.path.join(HERE, "scripts"))
from pms_gk_distractor_fix import (  # noqa: E402
    _type_of,
    _same_type_family,
    ensure_unique_options,
    GARBAGE,
)

LETTERS = "ABCD"
PLACEHOLDER = re.compile(
    r"^(option [bcd]|option [a-d]|alternative [abcd]|alt [abcd])$", re.I
)

# Topic suffix (after last ·) → syllabus code; first match wins (order matters).
TOPIC_RULES: list[tuple[str, str]] = [
    (r"currencies?\s*&\s*capitals", "a.xif"),
    (r"world leaders|elections?\s*&\s*(new\s+)?leaders|leaders?\s+who\s+took\s+office|leadership\s+changes", "a.xif"),
    (r"nobel\s+prizes?", "a.ix"),
    (r"un\s+secretary[- ]general|international\s+organisations?\s*&\s*headquarters", "a.ix"),
    (r"personalities\s+of\s+the\s+pakistan\s+movement|personalities\s*&\s*their\s+contributions", "a.ix"),
    (r"heads\s+of\s+state\s*&\s*government|notable\s+deaths", "a.ix"),
    (r"books?\s*&\s*authors?", "a.xii"),
    (r"cricket|fifa|hockey|olympics|commonwealth\s+games|sports?\s*&\s*awards|sports?\s+legends|sports?\s+2026", "a.xii"),
    (r"disasters,\s*science\s*&\s*sport", "a.xii"),  # sport-heavy CA bucket
    (r"folk\s+heritage|sufi\s+poets", "a.xii"),
    (r"climate\s+summits?\s*\(cop", "a.vi"),
    (r"global\s+governance|russia[–-]ukraine|crises?\s*&\s*conflicts|trade\s+wars?|nuclear\s+proliferation", "a.vi"),
    (r"israel[–-]gaza|middle\s+east\s+war|middle\s+east\s+2026|us[–-]israel\s+war\s+on\s+iran", "a.viii"),
    (r"americas\s*&\s*africa", "a.vi"),
    (r"world\s+2026:\s*politics|world\s+events,\s*late\s+2026|late\s+2026\s+updates", "a.vi"),
    (r"summits?\s*&\s*diplomacy\s+2026|economy,\s*energy\s*&\s*europe", "a.vi"),
    (r"space\s*&\s*disasters", "a.vi"),
    (r"kashmir|relations?\s+with\s+india|\bindia\b.*dispute", "a.vii"),
    (r"cpec|pak[- ]china|relations?\s+with\s+(china|us|russia)|putin|china-pakistan", "a.v"),
    (r"oic|muslim\s+world|arab\s+league", "a.iii"),
    (r"saarc|sco\s|asean|united\s+nations|nato\s|regional\s+organ", "a.iv"),
    (r"constitution|parliament\s*&\s*judiciary|1973\s+constitution|pakistan\s+movement|muslim\s+revival", "a.xi"),
    (r"pakistan\s+history|post-1947|founders,\s+accessions|milestones\s*&\s*firsts|agreements,\s+pacts", "a.xi"),
    (r"foreign\s+relations|diplomacy", "a.v"),  # default diplomacy → great powers unless narrowed below
    (r"global\s+indices|economic\s+survey|budget\s*&\s*imf|pakistan\s+economy|economy\s*&\s*infrastructure", "a.i"),
    (r"internal\s+security|disasters\s*&\s*climate|science\s*&\s*space|geography\s*&\s*resources", "a.i"),
    (r"cities\s*&\s*towns|heritage:\s*monuments|provinces,\s*heritage|resources\s*&\s*industry", "a.i"),
    (r"rankings?\s+and\s+reports", "a.i"),
    (r"institutions", "a.xi"),
    (r"world\s+gk", "a.xif"),
    (r"awards\s*&\s*honours", "a.xif"),  # state orders / foreign honours
]

TEXT_RULES: list[tuple[str, str]] = [
    (r"\b(islamiat|quran|hadith|prophet|ghazwa|ghazwat|caliph|khulafa|ramadan|hajj|zakat)\b", "k.all"),
    (r"\b(capital of|currency of|official currency|nicknamed|eternal city|city of seven hills)\b", "a.xif"),
    (r"\b(order of the rising sun|state honour|honour of|award(ed)?\s+the)\b", "a.xif"),
    (r"\b(president of|prime minister of|chancellor since|elected in .{0,20}202[4-6])\b", "a.xif"),
    (r"\b(secretary[- ]general|headquarters of|hq of|nobel (?:peace )?prize|nobel laureate)\b", "a.ix"),
    (r"\b(publishes the|publisher of).*(index|report|hunger|happiness)\b", "a.ix"),
    (r"\btheme of unga\b", "a.iv"),
    (r"\b(lucknow pact|montagu|rowlatt|treaty of|world war|wwi|wwii|assassination of|partition of)\b", "a.xi"),
    (r"\b(article \d+|1973 constitution|objectives resolution|basic principles committee)\b", "a.xi"),
    (r"\b(kashmir|line of control|loc\b|sir creek|indus waters treaty)\b", "a.vii"),
    (r"\b(gaza|palestine|israel|iran|syria|yemen|opec|middle east)\b", "a.viii"),
    (r"\b(cop\d+|paris agreement|kyoto|montreal protocol|climate treaty|unfccc|sdg\b|sustainable development goal)\b", "a.vi"),
    (r"\b(terrorism|nuclear proliferation|human trafficking|migration policy|ai governance|wto\b|trade war)\b", "a.vi"),
    (r"\b(un security council|peacekeeping|arms control)\b", "a.vi"),
    (r"\b(cpec|belt and road)\b", "a.v"),
    (r"\b(fort\b|shandur|rivers? (?:join|meet)|indus river|k2\b|siachen|hunza|mohenjo|harappa)\b", "a.i"),
    (r"\b(budget|fiscal|gdp|imf|psdp|fbr|inflation|cyber law|water scarcity)\b", "a.i"),
    (r"\b(cricket world cup|fifa|wimbledon|olympics|ballon d'or|asia cup|psl\b|icc\b)\b", "a.xii"),
    (r"\b(median|mode|probability|standard deviation)\b", "g.iii"),
    (r"\b(train .{0,40}speed|speed of .{0,20}train|two trains|ages? of .{0,30}years?)\b", "g.ii"),
    (r"\b(artemis|nasa|spacex|astronaut|orbit)\b", "a.vi"),
    (r"\b(percentage|ratio|lcm|hcf)\b", "g.i"),
]


def _topic(q):
    s = q.get("section") or ""
    parts = [p.strip() for p in s.split("·")]
    return (parts[-1] if parts else s).lower()


def _blob(q):
    return f"{q.get('text', '')} {q.get('section', '')}".lower()


def classify(q):
    blob = _blob(q)
    for pat, code in TEXT_RULES:
        if re.search(pat, blob, re.I):
            return code
    topic = _topic(q)
    for pat, code in TOPIC_RULES:
        if re.search(pat, topic, re.I):
            code = _refine_foreign_relations(q, code)
            return code
    cat = (q.get("category") or "").lower()
    if cat == "world gk":
        return "a.xif"
    if cat == "pakistan affairs":
        if re.search(r"\b(19|20)\d{2}\b", blob) and any(
            w in blob for w in ("movement", "pact", "constitution", "amendment", "election", "act")
        ):
            return "a.xi"
        return "a.i"
    if cat == "current affairs":
        if re.search(r"\b(champion|won the|medal|tournament|cup final)\b", blob):
            return "a.xii"
        if re.search(r"\b(prime minister|president|chancellor|minister)\b", blob) and "pakistan" not in blob:
            return "a.xif"
        return "a.i"
    return "a.i"


def _refine_foreign_relations(q, code):
    if code != "a.v":
        return code
    blob = _blob(q)
    if re.search(r"\b(india|kashmir|loc\b)\b", blob):
        return "a.vii"
    if re.search(r"\b(afghan|iran\b|china\b|india\b|saudi)\b", blob):
        return "a.ii"
    if re.search(r"\b(israel|gaza|palestine|syria|yemen|middle east)\b", blob):
        return "a.viii"
    if re.search(r"\b(oic|muslim world)\b", blob):
        return "a.iii"
    if re.search(r"\b(un\b|unesco|who\b|saarc|sco\b|asean)\b", blob):
        return "a.iv"
    return code


GARBAGE_DISTRACTORS = re.compile(
    r"(siachen glacier|alternative [abcd]|^option [abcd]$|"
    r"^lisbon$|^oslo$|^madrid$|^warsaw$|style manual for research|"
    r"refraction, reflection|gravitational pull of the moon|karl marx \(and engels\))",
    re.I,
)

ORG_POOL = [
    "World Bank", "International Monetary Fund", "World Economic Forum",
    "United Nations Development Programme", "Food and Agriculture Organization",
    "Transparency International", "Reporters Without Borders", "Amnesty International",
    "Welthungerhilfe and Concern Worldwide", "Institute for Economics and Peace",
]

PERSON_POOL = [
    "Olaf Scholz", "Emmanuel Macron", "Giorgia Meloni", "Keir Starmer",
    "Narendra Modi", "Benjamin Netanyahu", "Mohamed bin Zayed", "António Guterres",
    "Volodymyr Zelenskyy", "Recep Tayyip Erdoğan", "Luiz Inácio Lula da Silva",
    "Shehbaz Sharif", "Asif Ali Zardari", "Maryam Nawaz", "Imran Khan",
]

THEME_POOL = [
    "Peace for all, dignity for all",
    "Leaving no one behind",
    "Accelerating climate action",
    "Rebuilding trust and reigniting solidarity",
    "The future we want",
    "Acting together for the common future",
]

LAW_POOL = [
    "Fixed tenure for the Chief Justice (three years)",
    "Parliamentary panel to pick the CJP",
    "Judicial Commission reforms",
    "Constitutional Court establishment",
    "Removal of military courts",
]


def _is_bad_option(q, letter, correct):
    v = str(q["options"][letter]).strip()
    t = (q.get("text") or "").lower()
    if not v or PLACEHOLDER.match(v):
        return True
    if GARBAGE_DISTRACTORS.search(v):
        return True
    if GARBAGE.search(v) and not re.search(
        r"\b(flood|affected|population|people|subscriptions)\b", t
    ):
        return True
    at = _type_of(correct)
    vt = _type_of(v)
    if at in ("money", "year", "temp", "percent") and not _same_type_family(at, vt):
        return True
    cl, vl = correct.lower(), v.lower()
    if re.search(r"\b(million|billion|thousand)\b", cl) and not re.search(
        r"\b(million|billion|thousand|\d)\b", vl
    ):
        return True
    if re.search(r"\b(who|winner|formed|elected|chancellor|prime minister|president)\b", t):
        if vt in ("numeric",) and at in ("phrase", "text"):
            return True
        if re.search(r"^(lisbon|oslo|madrid|geneva|vienna)$", vl):
            return True
    if "capital of" in t and letter != q["answer"]:
        if re.search(r"\b(million|trillion|percent)\b", v, re.I):
            return True
        if v.isdigit():
            return True
    if "port" in t and "pakistan" in t:
        if re.search(r"\b(bin zayed|yulia|president|chancellor)\b", v, re.I):
            return True
        if v in ("New York", "Islamabad") and "capital" not in t:
            return True
    if re.search(r"\b(chancellor|president|prime minister)\b", t) and letter != q["answer"]:
        if vt == "numeric" and at == "phrase":
            return True
        if v in ("Five", "Sialkot", "Astana") and letter != q["answer"] and "capital" in t:
            pass  # capital Q may have city names
    if at == "year" and vt != "year" and not re.match(r"^\d{4}$", v):
        return True
    if at == "money" and vt != "money":
        return True
    cross_domain = re.compile(
        r"(refraction|gravitational pull|bacteria evolving|vice admiral|karl marx|"
        r"winter rain systems|allah's words|solar panel converting)",
        re.I,
    )
    if cross_domain.search(v) and not cross_domain.search(correct):
        return True
    if re.search(r"\bpublishes\b", t) and cross_domain.search(v):
        return True
    return False


def _distractor_pool(q):
    t = (q.get("text") or "").lower()
    ans_val = str(q["options"][q["answer"]]).strip()
    correct_l = ans_val.lower()

    if re.search(r"\bstands for\b", t) or "glof" in t:
        return [
            "Glacial Lake Outburst Flood",
            "Gross Local Output Factor",
            "Global Logistics Operations Framework",
            "General Land Ordinance Framework",
        ]
    if re.search(r"\barticle\s+\d+", t):
        return [
            "President's power to promulgate ordinances",
            "President acts on the advice of the Cabinet",
            "Supreme Court's original jurisdiction in matters of public importance",
            "Fundamental rights enforcement through writ jurisdiction",
            "Failure to comply with a time requirement does not invalidate an act",
        ]
    if "shandur" in t or "polo festival" in t:
        return ["Kaghan Valley", "Hunza Valley", "Swat Valley", "Naltar Valley"]
    if "derawar fort" in t or "fort is in" in t:
        return ["Thar desert", "Kharan desert", "Cholistan desert", "Thal desert"]
    if "security council" in t and "elected" in t:
        return [
            "Austria, Kyrgyzstan, Portugal, Trinidad and Tobago",
            "Brazil, India, Germany, Japan",
            "Pakistan, Egypt, South Africa, Mexico",
            "Canada, Spain, Poland, Indonesia",
        ]
    if "sdr" in t or "sdr" in correct_l or ("imf" in t and ("received" in t or "disburs" in t)):
        return ["SDR 500 million", "SDR 650 million", "SDR 820 million", "SDR 1.1 billion"]
    if "governor" in t and "state bank" in t:
        return ["Jameel Ahmad", "Murtaza Syed", "Reza Baqir", "Ashfaque Hassan Khan"]
    if "asean" in t and "headquarters" in t:
        return ["Jakarta, Indonesia", "Bangkok, Thailand", "Kuala Lumpur, Malaysia", "Singapore City"]
    if "kartarpur" in t:
        return [
            "Gurdwara Darbar Sahib, Kartarpur",
            "Gurdwara Panja Sahib, Hassan Abdal",
            "Golden Temple, Amritsar",
            "Nankana Sahib Gurdwara",
        ]
    if "casa-1000" in t:
        return [
            "Electricity from Kyrgyzstan and Tajikistan to Pakistan",
            "Natural gas pipeline from Iran to Pakistan",
            "Oil pipeline from Gwadar to Kashgar",
            "Fibre-optic link through Wakhan corridor",
        ]
    if "unesco world heritage" in t and "pakistan" in t:
        return [
            "Mohenjo-daro; Taxila; Takht-i-Bahi; Lahore Fort; Rohtas Fort",
            "Harappa; Multan shrines; Hingol National Park",
            "Makli necropolis; Ranikot Fort; Derawar Fort",
        ]
    if "agra summit" in t:
        return [
            "Musharraf–Vajpayee talks without a joint statement",
            "Agreement on Kashmir demilitarisation",
            "Launch of composite dialogue on all issues",
        ]
    if "nepal" in t and "election" in t:
        return [
            "Nepali Congress", "Communist Party of Nepal (UML)",
            "Rastriya Swatantra Party (RSP)", "Rastriya Prajatantra Party",
        ]
    if "israel" in t and "government" in t:
        return [
            "Benjamin Netanyahu (Likud)", "Yair Lapid (Yesh Atid)",
            "Gadi Eisenkot (Yashar)", "Benny Gantz (National Unity)",
        ]
    if re.search(r"\bmillion\b", correct_l) and not correct_l.startswith("sdr"):
        return [
            "About 20 million", "About 25 million", "About 30 million",
            "About 40 million", "About 45 million", "About 50 million",
        ]
    if _type_of(ans_val) == "money":
        base = ["Rs10.5 trillion", "Rs14.2 trillion", "Rs19.8 trillion", "Rs8.6 trillion", "Rs12.1 trillion"]
        return [x for x in base if x.lower() != correct_l]
    if _type_of(ans_val) == "percent":
        return ["4%", "6%", "8%", "10%", "12%"]
    if _type_of(ans_val) == "year":
        return ["2010", "2012", "2018", "2020", "2022", "2024"]
    if "distance" in t and re.search(r"\d", ans_val):
        return ["685,000 km", "890,000 km", "1.1 million km", "1.4 million km", "2.1 million km"]
    if "capital of" in t:
        return [
            "Tashkent", "Baku", "Dushanbe", "Ashgabat", "Kabul", "Tehran",
            "Ankara", "Cairo", "Jakarta", "Bangkok", "Nairobi", "Lima",
        ]
    if "currency of" in t or "official currency" in t:
        pool = [
            "Peso", "Dollar", "Euro", "Franc", "Rupee", "Bolivar", "Yen", "Dinar",
            "Riyal", "Lira", "Ringgit", "Won", "Taka", "Baht", "Lempira",
        ]
        return [c for c in pool if c.lower() not in correct_l and correct_l not in c.lower()]
    if "second-largest port" in t or ("port" in t and "pakistan" in t):
        return ["Gwadar", "Karachi Port", "Port Muhammad Bin Qasim", "Ormara"]
    if "theme" in t and "unga" in t:
        return THEME_POOL
    if "chief justice" in t and "chosen" in t:
        return [
            "The three senior-most SC judges, by a Special Parliamentary Committee",
            "The Judicial Commission of Pakistan with parliamentary ratification",
            "The President on the advice of the Prime Minister",
            "Senior puisne judges by order of seniority alone",
        ]
    if "amendment" in t and "introduced" in t:
        return LAW_POOL
    if "nobel" in t:
        return [
            "Chiral catalysts in asymmetric synthesis",
            "Quantum dots in nanotechnology",
            "mRNA vaccine technology",
            "CRISPR gene editing",
            "Graphene applications",
        ]
    if "artemis" in t or "crew" in t:
        return [
            "Reid Wiseman, Victor Glover, Christina Koch, Jeremy Hansen",
            "Four NASA astronauts on a lunar flyby",
            "Commander Reid Wiseman with three mission specialists",
            "A test flight without a crew",
        ]
    if "t20 world cup" in t or "records" in t and "cricket" in t or "india set" in t:
        return [
            "First team to defend the T20 title",
            "Most sixes in a T20 World Cup final",
            "Undefeated run through the tournament",
            "Highest team total in a World Cup final",
        ]
    if "apec" in t or "sidelines" in t:
        return [
            "First Xi–Trump summit since 2019",
            "US–China trade framework announced",
            "Joint statement on Taiwan straits",
            "Bilateral meeting on semiconductor exports",
        ]
    if "publishes" in t or "publisher" in t:
        return ORG_POOL
    if "wto" in t or "moratorium" in t:
        return [
            "Moratorium on fisheries subsidies",
            "Moratorium on IP waivers for vaccines",
            "Moratorium on customs duties on electronic transmissions",
            "Moratorium on digital services taxes",
        ]
    if re.search(r"\bwhat is\b", t) and ("report" in t or "index" in t or "world bank" in t):
        return [
            "An annual ranking of business regulatory environments",
            "A composite index of peacefulness across countries",
            "The report that replaced Ease of Doing Business to assess business environments",
            "A database tracking sovereign debt vulnerabilities",
        ]
    if "signatories" in t or "agreement" in t and "covered" in t:
        return [
            "Energy cooperation and LNG supply",
            "Defence production and joint exercises",
            "Investment protection and tax treaties",
            "Labour mobility and skilled migration",
        ]
    if "civil war" in t and "between" in t:
        return [
            "The Sudanese Armed Forces and the Rapid Support Forces",
            "Government forces and rebel militias in Darfur",
            "The army and paramilitary Hayat Tahrir al-Sham",
            "Northern and southern separatist factions",
        ]
    if re.search(r"\b(who|winner|formed|elected|government)\b", t):
        return PERSON_POOL
    if re.search(r"\b(chancellor|prime minister|president)\b", t):
        return PERSON_POOL
    if "largest single expenditure" in t or ("budget" in t and "expenditure" in t):
        return ["Defence expenditure", "Federal PSDP", "Pensions & allowances", "Subsidies"]
    if "expenditure head" in t:
        return ["Debt servicing / markup", "Defence expenditure", "Federal PSDP", "Pensions & allowances"]
    if len(ans_val) > 55:
        return [
            "A multilateral pledge on climate finance for developing states",
            "An emergency session on regional security cooperation",
            "A framework treaty on cross-border digital trade",
            "A humanitarian corridor agreement for conflict zones",
        ]
    return THEME_POOL + LAW_POOL + PERSON_POOL


def fix_options(q):
    orig_opts = dict(q["options"])
    opts = dict(orig_opts)
    ans = q["answer"]

    for _ in range(4):
        correct = str(opts[ans]).strip()
        pool = [p for p in _distractor_pool(q) if p.strip().lower() != correct.lower()]
        used = {correct.lower()}
        for v in opts.values():
            used.add(str(v).strip().lower())
        pi = 0
        any_fix = False
        for L in LETTERS:
            if L == ans:
                continue
            q_tmp = {**q, "options": opts}
            if not _is_bad_option(q_tmp, L, correct):
                continue
            cand = None
            while pi < len(pool):
                c = pool[pi]
                pi += 1
                if c.lower() not in used:
                    cand = c
                    break
            if cand:
                opts[L] = cand
                used.add(cand.lower())
                any_fix = True
        q2 = {**q, "options": opts}
        if ensure_unique_options(q2):
            opts = dict(q2["options"])
        if not any_fix:
            break

    changed = any(str(orig_opts[L]) != str(opts[L]) for L in LETTERS)
    return opts, changed


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    questions = []
    for i in range(1, 17):
        path = os.path.join(BATCH_DIR, f"batch-{i:03d}.json")
        questions.extend(json.load(open(path, encoding="utf-8"))["questions"])
    questions.sort(key=lambda q: q["id"])
    assert len(questions) == 1600
    assert questions[0]["id"] == 1 and questions[-1]["id"] == 1600

    mmap = {}
    overrides = {}
    fixes = 0
    from collections import Counter

    counts = Counter()
    for q in questions:
        code = classify(q)
        mmap[str(q["id"])] = code
        counts[code] += 1
        orig = dict(q["options"])
        new_opts, ch = fix_options(q)
        if ch:
            fixes += 1
            overrides[str(q["id"])] = {L: new_opts[L] for L in LETTERS}
            # verify answer unchanged
            if new_opts[q["answer"]] != orig[q["answer"]]:
                raise SystemExit(f"Q{q['id']}: correct option text changed")

    out = {"map": mmap, "options": overrides}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    print(f"Wrote {OUT}")
    print(f"Mapped {len(mmap)} questions, {fixes} distractor fixes")
    for code, n in sorted(counts.items(), key=lambda x: (-x[1], x[0])):
        print(f"  {code}: {n}")


if __name__ == "__main__":
    main()