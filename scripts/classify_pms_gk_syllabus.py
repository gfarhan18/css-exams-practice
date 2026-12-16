#!/usr/bin/env python3
"""Classify each PMS GK MCQ to PPSC syllabus section and sub-point (pass 2)."""
import re

# --- Ordered patterns: first match wins (most specific first) ---
DOMAIN_RULES = [
    (r"[\u0600-\u06FF]", "j", "all"),
    (r"\b(synonym|antonym|one-?word substitution|idiom|proverb|preposition|punctuation|grammar|analogy|part[s]? of speech)\b", "i", "all"),
    (r"\b(urdu literature|urdu poet|nazm|ghazal|baba-e-urdu|sahib-e-diwan|mirza ghalib|iqbal's|manto)\b", "j", "all"),
    (r"\b(quran|surah|hadith|sunnah|prophet\s*ﷺ|ramadan|hajj|zakat|ghazwa|ghazwat|sariyya|khulafa|namaz|wudu|baiat|masjid)\b", "k", "all"),
    (r"\b([A-Z]{2,8})\s+stands for\b", "f", "i"),
    (r"\b(artificial intelligence|machine learning|chatgpt|neural network)\b", "f", "v"),
    (r"\b(cyber(?:security)?|malware|ransomware|phishing)\b", "f", "vi"),
    (r"\b(ms\s*word|excel|powerpoint|spreadsheet)\b", "f", "ii"),
    (r"\b(computer|cpu|ram|rom|software|hardware|operating system|database|algorithm|html|http|wifi|lan|usb)\b", "f", "i"),
    (r"\b(gps|fiber\s*optics|5g|telecom)\b", "f", "iv"),
    (r"\b(median|mode|mean|probability|standard deviation|statistics)\b", "g", "iii"),
    (r"\b(speed|distance|train |time and work|ages? of)\b", "g", "ii"),
    (r"\b(percentage|ratio|lcm|hcf|profit|interest|algebra|matrix|area of|perimeter)\b", "g", "i"),
]

SCIENCE_RULES = [
    (r"\b(ethanol|rectified spirit|absolute alcohol|methanol|spirit)\b", "b", "v"),
    (r"\b(boils at|melting point|freezing point|liquid nitrogen|liquid oxygen|absolute zero)\b", "b", "iv"),
    (r"\b(solar system|planet|galaxy|asteroid|comet|light year|black hole)\b", "b", "i"),
    (r"\b(earthquake|tsunami|cyclone|richter|natural disaster)\b", "b", "ii"),
    (r"\b(solar panel|wind turbine|hydropower|fossil fuel|renewable energy|petroleum|coal)\b", "b", "iii"),
    (r"\b(renewable energy|energy conservation|solar energy)\b", "d", "viii"),
    (r"\b(mineral|mining|ore|bauxite|gold mine)\b", "b", "vi"),
    (r"\b(atom|molecule|electron|proton|neutron|bonding|radiation|ohm|newton|boyle|pascal|isotope|valency)\b", "b", "iv"),
    (r"\b(acid|base|polymer|plastic|chemical property|alloy)\b", "b", "v"),
    (r"\b(vaccine|immuniz|disease caused|pathogen|malaria|diabetes|hepatitis|tuberculosis|covid)\b", "c", "v"),
    (r"\b(vitamin\s+[a-k])\b", "c", "v"),
    (r"\b(dna|gene|genetics|chromosome|biotechnology|crispr)\b", "c", "viii"),
    (r"\b(cell|nucleus|mitochondria|enzyme|protein|lipid|carbohydrate)\b", "c", "ii"),
    (r"\b(heart|liver|kidney|lung|brain|human body|organ|blood group)\b", "c", "iv"),
    (r"\b(plant|animal|photosynthesis|species|mammal|bacteria|virus)\b", "c", "iii"),
    (r"\b(ecosystem|food chain|biodiversity|endangered species)\b", "c", "vi"),
    (r"\b(glacier|highest peak|longest river|largest lake|deepest ocean|continent|desert|mountain range)\b", "d", "i"),
    (r"\b(ozone|greenhouse|cfc|global warming|climate change|smog|aqi)\b", "d", "ii"),
    (r"\b(kyoto|montreal protocol|paris agreement|unfccc|carbon credit)\b", "d", "iii"),
    (r"\b(water pollution|waste management|recycling|landfill)\b", "d", "iv"),
    (r"\b(sdg|sustainable development goal)\b", "d", "v"),
    (r"\b(water scarcity|virtual water|water conservation)\b", "d", "vii"),
    (r"\b(si unit|instrument (?:used )?to measure|barometer|thermometer|ammeter|voltmeter)\b", "h", "iii"),
    (r"\b(invented by|discovered by|law of|theory of|principle of)\b", "h", "ii"),
    (r"\b(father of|nobel prize (?:in|for)? physics|chemistry|medicine)\b", "h", "i"),
    (r"\b(einstein|newton|darwin|pasteur|edison|tesla|fleming)\b", "h", "i"),
]

FOOD_RULES = [
    (r"\b(pasteuri[sz]|food preserv|refrigeration|canning|deterioration of fruit)\b", "e", "ii"),
    (r"\b(food adulterat|pfa\b|pakistan food authority|food safety|food regulation)\b", "e", "v"),
    (r"\b(hunger index|global hunger|undernourish|welthungerhilfe|food security|famine)\b", "e", "iii"),
    (r"\b(pasteuris|pasteuri[sz]ation|louis pasteur)\b", "e", "ii"),
    (r"\b(preserving food|salt or sugar|food preserv)\b", "e", "ii"),
    (r"\b(hunger.*serious|classifies hunger|global hunger index)\b", "e", "iii"),
    (r"\b(balanced diet|nutrition|nutrient|calorie|dietary|public health nutrition|malnutrition)\b", "e", "i"),
    (r"\b(mineral deficiency|iron deficiency|iodine in salt)\b", "e", "iv"),
]

CA_RULES = [
    (r"\b(budget|fiscal|gdp|imf|psdp|debt servicing|finance minister|fbr|inflation target|cyber law)\b", "a", "i"),
    (r"\b(kashmir|loc|line of control|indus waters treaty|sir creek|relations? with india)\b", "a", "vii"),
    (r"\b(israel|palestine|gaza|iran|syria|yemen|saudi|middle east|opec)\b", "a", "viii"),
    (r"\b(oic|muslim world|arab league)\b", "a", "iii"),
    (r"\b(cpec|pak-china|us-pak|putin|china-pakistan)\b", "a", "v"),
    (r"\b(united nations|unesco|who |world bank|fao|wfp|world food programme|nato |saarc|sco |asean|ecowas)\b", "a", "iv"),
    (r"\b(secretary[- ]general|nobel (?:peace )?prize|nobel laureate|red cross|amnesty|wwf|greenpeace|ingos?|ngo headquarters|founded (?:the )?)\b", "a", "ix"),
    (r"\b(globalization|globalisation|wto|free trade area|trade bloc)\b", "a", "x"),
    (r"\b(terrorism|human rights|nuclear proliferation|climate change policy|migration crisis|non-state actor)\b", "a", "vi"),
    (r"\b(olympics|fifa|cricket world cup|wimbledon|world cup|t20|asia cup)\b", "a", "xii"),
    (r"\b(currency of|capital of|official currency|nicknamed|eternal city|city of seven hills|known as the .{3,20} city)\b", "a", "vi"),
    (r"\b(international day of|world .{3,25} day)\b", "a", "vi"),
]

# History / polity → a.xi (stay here)
AXI_RULES = [
    r"\b(treaty|pact|accord|agreement)\b.*\b(19|20)\d{2}\b",
    r"\b(world war|wwi|wwii|civil war|war of \d{4}|battle of|assassination of|independence act|partition of)\b",
    r"\b(lucknow pact|montagu|chelmsford|rowlatt|khilafat|pakistan resolution|lahore resolution|objectives resolution)\b",
    r"\b(article \d+|1973 constitution|constitution of pakistan|basic principles committee)\b",
    r"\b(prime minister of pakistan|president of pakistan|governor general|chief minister punjab)\b",
    r"\b(election \d{4}|general election|referendum)\b",
    r"\b(revolution of|renaissance|reformation|cold war|berlin wall|soviet union)\b",
    r"\b(founded in \d{4}|established in \d{4})\b.*\b(party|league|movement)\b",
]


def _text(q):
    return q.get("text") or ""


def _tl(q):
    return _text(q).lower()


def _cat(q):
    return q.get("category") or ""


def _topic(q):
    s = q.get("section") or ""
    parts = [p.strip() for p in s.split("·")]
    return (parts[-1] if parts else s).lower()


def _match_rules(text, rules):
    for pat, sec, sub in rules:
        if re.search(pat, text, re.I):
            return sec, sub
    return None


def _is_math(text):
    tl = text.lower()
    if re.search(r"\b\d+\s*%", text):
        return True
    return any(k in tl for k in (" ratio", "percentage", "lcm", " hcf ", "algebra", "matrix"))


def _is_axi_eligible(text):
    tl = text.lower()
    for pat in AXI_RULES:
        if re.search(pat, tl, re.I):
            return True
    if any(
        k in tl
        for k in (
            "pakistan movement",
            "muslim league",
            "quaid",
            "jinnah",
            "liaquat",
            "bhutto",
            "zulfikar",
            "benazir",
            "nawaz sharif",
            "imran khan",
            "national assembly",
            "senate of pakistan",
        )
    ):
        return True
    if re.search(r"\b(19|20)\d{2}\b", text) and any(
        w in tl for w in ("signed", "formed", "passed", "established", "merged", "annexed", "independence", "partition")
    ):
        return True
    return False


def classify_mcq(q):
    text = _text(q)
    tl = _tl(q)
    cat = _cat(q)
    topic = _topic(q)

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

    r = _match_rules(text, CA_RULES)
    if r:
        return r

    # Category hints (PDF parts)
    if cat == "Islamiat":
        return "k", "all"
    if cat == "Urdu & English":
        if "urdu" in topic and "english" not in topic.split()[0:1]:
            return "j", "all"
        return "i", "all"
    if cat == "Computer & AI":
        return ("f", "v") if "ai" in topic else ("f", "i")
    if cat == "General (Inventions, Units)":
        return ("h", "iii") if "unit" in topic or "instrument" in topic else ("h", "ii")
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
    if cat == "Pakistan Affairs":
        return ("a", "xi") if _is_axi_eligible(text) else ("a", "i")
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


def spot_fix_overrides(q, section, sub):
    fixes = {3771: ("k", "all"), 4109: ("k", "all"), 4611: ("k", "all"), 5355: ("k", "all")}
    if q["id"] in fixes:
        return fixes[q["id"]]
    return section, sub


def force_reclassify_axi(q, section, sub):
    """Second pass: drain misplaced items from a.xi."""
    if section != "a" or sub != "xi":
        return section, sub
    text = _text(q)
    tl = _tl(q)
    cat = _cat(q)

    for rules in (DOMAIN_RULES, SCIENCE_RULES, FOOD_RULES):
        r = _match_rules(text, rules)
        if r:
            return r

    if cat == "Islamiat":
        return "k", "all"
    if cat == "Computer & AI":
        return ("f", "v") if "ai" in _topic(q) else ("f", "i")
    if cat == "Urdu & English":
        return ("j", "all") if "urdu" in _topic(q) else ("i", "all")
    if cat == "General (Inventions, Units)":
        return ("h", "iii") if "unit" in _topic(q) or "instrument" in tl else ("h", "ii")
    if cat == "Everyday Science":
        r = _match_rules(text, SCIENCE_RULES)
        return r if r else ("b", "iv")
    if cat == "Geography":
        return "d", "i"

    if cat == "World GK" and not _is_axi_eligible(text):
        return "a", "vi"
    if cat == "PMS/PPSC Past Papers" and not _is_axi_eligible(text):
        r = _match_rules(text, SCIENCE_RULES + FOOD_RULES + DOMAIN_RULES)
        if r:
            return r
        return "a", "vi"

    if not _is_axi_eligible(text):
        r = _match_rules(text, CA_RULES)
        if r and r != ("a", "xi"):
            return r
        if re.search(
            r"\b(currency|capital|glacier|boils|ethanol|spirit|nitrogen|vitamin|disease|computer|nobel)\b",
            tl,
        ):
            r = _match_rules(text, SCIENCE_RULES + FOOD_RULES + DOMAIN_RULES)
            if r:
                return r
            return "a", "vi"
        if cat in ("Current Affairs",) and not re.search(r"\b(19|20)\d{2}\b", text):
            return "a", "i"
        return "a", "vi"

    return section, sub