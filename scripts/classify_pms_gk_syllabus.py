#!/usr/bin/env python3
"""Classify each PMS GK MCQ to PPSC syllabus section and sub-point."""
import re

# Ordered text rules: first match wins (more specific patterns first).
TEXT_RULES = [
    # Islamic Studies
    (r"[\u0600-\u06FF]", "j", "all"),
    (r"\b(namaz|salah|sawm|wudu|ghusl|kusoof|khusuf|eid|zakat|muawiya|muawiyah|baiat|ba'i?at|tarikh al-rusul|hujjatullah|shah waliullah|faraizi|khulafa|caliph|companions of the prophet)\b", "k", "all"),
    (r"\b(quran|surah|surahs|ayah|hadith|hadiths|sunnah|prophet\s*ﷺ|muhammad\s*\(pbuh\)|hijrat|ghazwa|ghazwat|sariyya|pillars?\s+of\s+islam|shahadah|hajj|ramadan|masjid|umrah|baitullah)\b", "k", "all"),
    # English language
    (r"\b(synonym|antonym|one-?word substitution|idiom|proverb|preposition|punctuation|part[s]? of speech|grammar|analogy|homophone|spell(?:ing)?)\b", "i", "all"),
    (r"\bmeans the same as\b", "i", "all"),
    # Urdu literature (questions in English about Urdu)
    (r"\b(urdu literature|urdu poet|nazm|ghazal|baba-e-urdu|khuda-e-sukhan|sahib-e-diwan|mirza ghalib|allama iqbal|faiz ahmad|manto|prem chand|iqbal's)\b", "j", "all"),
    # Comp abbreviations / IT
    (r"\b([A-Z]{2,8})\s+stands for\b", "f", "i"),
    (r"\b(arp|tcp|http|https|html|css|url|pdf|dvd|usb|wifi|lan|wan|sql)\b", "f", "i"),
    # Math
    (r"\b(median|mode|mean|standard deviation|variance|probability)\b", "g", "iii"),
    (r"\b(speed|distance|time taken|ages? of|average age|train leaves)\b", "g", "ii"),
    (r"\b(percentage|ratio|proportion|lcm|hcf|gcd|profit|loss|interest|area of|perimeter|volume|algebra|matrix|determinant|sequence|arithmetic)\b", "g", "i"),
    # Computer / IT
    (r"\b(artificial intelligence|machine learning|chatgpt|neural network|deep learning)\b", "f", "v"),
    (r"\b(cyber(?:security)?|firewall|malware|ransomware|phishing|encryption|password policy)\b", "f", "vi"),
    (r"\b(email|smtp|http|www|social media|facebook|twitter|instagram|linkedin)\b", "f", "iii"),
    (r"\b(gps|fiber\s*optics|satellite communication|4g|5g|telecom)\b", "f", "iv"),
    (r"\b(ms\s*word|ms\s*excel|powerpoint|spreadsheet|pivot table)\b", "f", "ii"),
    (r"\b(computer|cpu|ram|rom|hardware|software|operating system|windows|linux|byte|bit|algorithm|database|html|programming)\b", "f", "i"),
    # Diseases / health / vitamins
    (r"\b(vitamin\s*[a-k]|vaccine|immunization|disease caused|symptom[s]? of|pathogen|diabetes|malaria|tuberculosis|hepatitis|cancer|covid)\b", "c", "v"),
    (r"\b(heart|liver|kidney|lung|brain|pancreas|stomach|intestine|blood|bone marrow)\b.*\b(function|organ|secrete|filter)\b", "c", "iv"),
    (r"\b(human body|largest organ|smallest bone|number of bones|blood group)\b", "c", "iv"),
  # Biology
    (r"\b(dna|rna|gene|genome|chromosome|genetics|crispr|biotechnology|clone|synthetic biology)\b", "c", "viii"),
    (r"\b(cell|nucleus|mitochondria|organelle|protein|enzyme|lipid|carbohydrate|amino acid)\b", "c", "ii"),
    (r"\b(plant|photosynthesis|chlorophyll|animal|species|mammal|bird|reptile|bacteria|virus|fungi)\b", "c", "iii"),
    (r"\b(ecosystem|food chain|habitat|biodiversity|endangered|conservation)\b", "c", "vi"),
    # Food science
    (r"\b(food adulteration|food safety|preservative|nutrition|balanced diet|calorie|carbohydrate intake)\b", "e", "i"),
    (r"\b(food security|world hunger|famine)\b", "e", "iii"),
    # Environment
    (r"\b(aqi|air quality index|smog)\b", "d", "vi"),
    (r"\b(kyoto|montreal protocol|paris agreement|cop\d+|unfccc|carbon credit)\b", "d", "iii"),
    (r"\b(ozone\s*(?:layer|depletion)|cfc|greenhouse\s*gas|global warming|climate change)\b", "d", "ii"),
    (r"\b(water scarcity|virtual water|water conservation|indus water)\b", "d", "vii"),
    (r"\b(sustainable development goals?|sdgs?)\b", "d", "v"),
    (r"\b(pollution|recycling|waste management|landfill)\b", "d", "iv"),
    (r"\b(ecosystem|biosphere|water cycle|rock types?|sedimentary|igneous|metamorphic)\b", "d", "i"),
    # Physical sciences
    (r"\b(solar system|galaxy|milky way|universe|planet|asteroid|comet|black hole|light year|astronom)\b", "b", "i"),
    (r"\b(earthquake|tsunami|cyclone|hurricane|natural disaster|richter)\b", "b", "ii"),
    (r"\b(solar power|wind energy|hydropower|fossil fuel|renewable energy|nuclear energy|petroleum|coal)\b", "b", "iii"),
    (r"\b(mineral|mining|ore|bauxite|copper mine|gold mine)\b", "b", "vi"),
    (r"\b(atom|atomic|molecule|electron|proton|neutron|chemical bond|radiation|physics law|newton|ohm|boyle|pascal)\b", "b", "iv"),
    (r"\b(plastic|polymer|metal alloy|chemical property|acid|base|salt solution)\b", "b", "v"),
    # General scientists / inventions / units
    (r"\b(si unit|unit of|instrument used to measure|barometer|thermometer|ammeter|voltmeter|speedometer)\b", "h", "iii"),
    (r"\b(invented by|discovered by|father of|nobel prize|law of|theory of|principle of)\b", "h", "ii"),
    (r"\b(einstein|newton|darwin|pasteur|edison|tesla|curie|galileo|fleming|stephen hawking)\b", "h", "i"),
    # Current affairs — Pakistan economy / policy
    (r"\b(budget|fiscal|gdp|imf programme|inflation target|psdp|debt servicing|finance minister|fbr|tax revenue)\b", "a", "i"),
    (r"\b(cyber\s*law|prevention of electronic crimes|data protection)\b", "a", "i"),
    (r"\b(indus river|water dispute|dams? in pakistan|tarbela|mangla|diamer-bhasha)\b", "a", "i"),
    # Kashmir / India
    (r"\b(kashmir|loc|line of control|article 370|indus waters treaty|sir creek)\b", "a", "vii"),
    (r"\b(relations? with india|indian pm|modi|nehru)\b", "a", "vii"),
    # Middle East
    (r"\b(israel|palestine|gaza|hamas|hezbollah|iran|syria|yemen|saudi arabia|uae|middle east|opec|red sea crisis)\b", "a", "viii"),
    # Muslim world
    (r"\b(oic|organisation of islamic cooperation|muslim world|arab league|erdogan|riyadh summit)\b", "a", "iii"),
    # Pakistan & major powers
    (r"\b(cpec|pak-china|pakistan-china|us-pak|pakistan-us|putin|russia-pak|eu-pak|brexit)\b", "a", "v"),
    # Intl orgs
    (r"\b(united nations|un charter|unesco|who |world health|world bank|imf |nato |saarc|sco |asean|eco |arf)\b", "a", "iv"),
    # Global issues
    (r"\b(terrorism|human rights|nuclear proliferation|non-state actor|global north|human security|migration crisis|trade war|wto )\b", "a", "vi"),
    # Sports / culture
    (r"\b(odi|icc ranking|fifa|olympics|cricket world cup|wimbledon|nobel prize (?:for )?literature|oscar|grammy|world cup|t20|asia cup|champions trophy|winter olympics)\b", "a", "xii"),
    # Pakistan static / borders
    (r"\b(durand line|radcliffe line|boundary line between pakistan|1973 constitution|objectives resolution|bicameral legislature|article \d+ of (?:the )?constitution)\b", "a", "i"),
    (r"\b(kahuta|krl|suparco|nuclear pakistan|chashma nuclear)\b", "a", "i"),
    # Physical geography landmarks
    (r"\b(tirich mir|k2|nanga parbat|hunza|gilgit|sphinx|brahmaputra|mount everest|hindu kush|karakoram|sahara|amazon river|nile river)\b", "d", "i"),
    (r"\b(international day of|world \w+ day)\b", "a", "vi"),
]


def _t(q):
    return (q.get("text") or "").lower()


def _topic(q):
    s = q.get("section") or ""
    parts = [p.strip() for p in s.split("·")]
    return (parts[-1] if parts else s).lower()


def _cat(q):
    return q.get("category") or ""


def _match_topic(topic, *fragments):
    return any(f.lower() in topic for f in fragments)


def _is_math(text):
    tl = text.lower()
    if re.search(r"\b\d+\s*%", text):
        return True
    keys = (
        " ratio", "percentage", "average of", "algebra", "geometry", "matrix",
        "determinant", " lcm ", " hcf ", "profit", "simple interest", "compound interest",
    )
    return any(k in tl for k in keys)


def classify_by_text(text):
    for pat, sec, sub in TEXT_RULES:
        if re.search(pat, text, re.I):
            return sec, sub
    return None


def classify_by_category_topic(q):
    """Use legacy category + PDF topic labels (non-exam)."""
    text = _t(q)
    topic = _topic(q)
    cat = _cat(q)

    if cat == "Urdu & English":
        if _match_topic(topic, "urdu literature", "urdu literature", "baba-e", "sukhan", "diwan") and not _match_topic(topic, "english vocabulary", "english idiom"):
            return "j", "all"
        return "i", "all"

    if cat == "Islamiat":
        return "k", "all"

    if cat == "Computer & AI":
        if _match_topic(topic, "ai", "artificial intelligence", "emerging technology"):
            return "f", "v"
        if _match_topic(topic, "network", "cyber", "security"):
            return "f", "vi" if "cyber" in topic or "security" in topic else "iii"
        if _match_topic(topic, "ms office", "word", "excel", "powerpoint"):
            return "f", "ii"
        return "f", "i"

    if cat == "General (Inventions, Units)":
        if _match_topic(topic, "unit", "instrument", "measurement"):
            return "h", "iii"
        if _match_topic(topic, "scientist"):
            return "h", "i"
        return "h", "ii"

    if cat == "Everyday Science":
        if _match_topic(topic, "invention", "units", "instruments"):
            return "h", "iii"
        if _match_topic(topic, "space", "astronomy"):
            return "b", "i"
        if _match_topic(topic, "earthquake", "tsunami", "cyclone", "disaster"):
            return "b", "ii"
        if _match_topic(topic, "energy", "power"):
            return "b", "iii"
        if _match_topic(topic, "chemistry", "physics", "matter", "physical sciences"):
            return "b", "iv"
        if _match_topic(topic, "biotech", "genetics"):
            return "c", "viii"
        if _match_topic(topic, "disease", "health", "vitamin", "vaccine"):
            return "c", "v"
        if _match_topic(topic, "human body", "organ"):
            return "c", "iv"
        if _match_topic(topic, "plant", "animal", "biology"):
            return "c", "iii"
        if _match_topic(topic, "climate", "environment", "ecology"):
            return "d", "i"
        if _match_topic(topic, "agriculture", "soil", "crop"):
            return "c", "iii"
        return "b", "iv"

    if cat == "Geography":
        if _match_topic(topic, "physical", "rivers", "mountains", "deserts"):
            return "d", "i"
        if "pakistan" in text:
            return ("a", "ii") if any(x in text for x in ("india", "afghanistan", "iran", "china", "pass")) else ("a", "xi")
        return "d", "i"

    if cat == "Pakistan Affairs":
        if _match_topic(topic, "constitution", "parliament", "judiciary", "article"):
            return "a", "i"
        if _match_topic(topic, "foreign", "kashmir"):
            return "a", "vii"
        return "a", "xi"

    if cat == "Current Affairs":
        if _match_topic(topic, "budget", "economy", "imf"):
            return "a", "i"
        if _match_topic(topic, "india", "kashmir"):
            return "a", "vii"
        if _match_topic(topic, "sport", "olympic", "fifa", "cricket"):
            return "a", "xii"
        if _match_topic(topic, "middle east", "israel"):
            return "a", "viii"
        return "a", "xi"

    if cat == "World GK":
        if _match_topic(topic, "organisation", "headquarter", "international organisation"):
            return "a", "iv"
        if _match_topic(topic, "history", "war", "battle", "treaty"):
            return "a", "xi"
        if _match_topic(topic, "capital", "currency", "countries"):
            return "a", "xi"
        return "a", "xi"

    return None


def classify_mcq(q):
    text = q.get("text") or ""
    tl = _t(q)

    if _is_math(text):
        if re.search(r"\b(median|mode|mean|probability|statistics)\b", tl):
            return "g", "iii"
        if re.search(r"\b(speed|distance|train|age)\b", tl):
            return "g", "ii"
        return "g", "i"

    hit = classify_by_text(text)
    if hit:
        return hit

    hit = classify_by_category_topic(q)
    if hit:
        return hit

    # weak fallback
    cat = _cat(q)
    defaults = {
        "Islamiat": ("k", "all"),
        "Computer & AI": ("f", "i"),
        "Urdu & English": ("i", "all"),
        "General (Inventions, Units)": ("h", "ii"),
        "Everyday Science": ("b", "iv"),
        "Geography": ("d", "i"),
    }
    if cat in defaults:
        return defaults[cat]

    return "a", "xi"


def spot_fix_overrides(q, section, sub):
    fixes = {3771: ("k", "all"), 4109: ("k", "all"), 4611: ("k", "all"), 5355: ("k", "all")}
    if q["id"] in fixes:
        return fixes[q["id"]]
    return section, sub