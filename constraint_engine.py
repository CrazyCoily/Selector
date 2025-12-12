import re
from typing import List, Dict, Any

# small curated lists (extendable)
INDUSTRIES = ["tech", "finance", "healthcare", "education", "manufacturing", "design"]
SKILLS = ["python", "sql", "react", "node", "django", "fastapi", "java", "c++", "excel"]
CONTRACTS = ["full-time", "part-time", "contract", "freelance", "internship"]

LOW_INTENT_WORDS = ["idk", "maybe", "something", "whatever", "chill"]

currency_pattern = re.compile(r"rm\s*([0-9,]+)|\$([0-9,]+)|([0-9]{1,3}(?:,[0-9]{3})+)|\b([0-9]{3,6})\b", re.I)
number_pattern = re.compile(r"(\d+)(k)?", re.I)

def extract_salary(text: str):
    # simple heuristics: find numbers with currency or 'k'
    matches = re.findall(r"(?:rm|sgd|\$)\s*([0-9,]+k?)", text, flags=re.I)
    if matches:
        # take the first plausible
        m = matches[0].lower().replace(",", "")
        if m.endswith("k"):
            return int(float(m[:-1]) * 1000)
        return int(re.sub(r"[^\d]", "", m))
    # fallback: find patterns like '6k' or '6000'
    m = re.search(r"\b(\d{1,2})k\b", text, flags=re.I)
    if m:
        return int(m.group(1)) * 1000
    m2 = re.search(r"\b(\d{4,6})\b", text)
    if m2:
        return int(m2.group(1))
    return None

def find_any(words: List[str], text: str):
    found = []
    for w in words:
        if re.search(r"\b" + re.escape(w) + r"\b", text, flags=re.I):
            found.append(w)
    return found

def parse_goal_to_constraints(text: str) -> Dict[str, Any]:
    txt = text.lower()
    text = text.strip()
    notes = []
    
    if not text:
        return {
            "constraints": {},
            "contradictions": [],
            "confidence": 0.0,
            "status": "invalid_input",
            "notes": ["empty_input"]
        }


    fields = {
        "industry": [],
        "location": [],
        "remote": None,
        "salary_min": None,
        "hours_max": None,
        "contract_type": [],
        "skills": [],
        "stress_tolerance": None,
        "growth_required": None
    }
    confidence = 0.5
    contradictions = []

    # intent detection (simple)
    if any(word in txt for word in ["job", "work", "hiring", "position", "role"]):
        intent = "job_search"
    elif any(word in txt for word in ["house", "apartment", "rent", "lease"]):
        intent = "housing"
    else:
        intent = "general"

    # industries
    fields["industry"] = find_any(INDUSTRIES, txt)

    # skills
    fields["skills"] = find_any(SKILLS, txt)
    if fields["skills"]:
        confidence += 0.05 * len(fields["skills"])

    # remote detection
    if re.search(r"\b(remote|work from home|wfh|work-from-home)\b", txt):
        fields["remote"] = True
        confidence += 0.05
    if re.search(r"\b(onsite|on-site|must be on site|must be onsite|in office)\b", txt):
        fields["remote"] = False
        confidence += 0.05

    # contract type
    for c in CONTRACTS:
        if re.search(r"\b" + re.escape(c) + r"\b", txt):
            fields["contract_type"].append(c)
            confidence += 0.03

    # salary
    salary = extract_salary(txt)
    if salary:
        fields["salary_min"] = salary
        confidence += 0.1

    # hours detection
    if re.search(r"\b(part ?time|part-time)\b", txt):
        fields["hours_max"] = 20
    if re.search(r"\b(full ?time|full-time)\b", txt):
        fields["hours_max"] = 40

    # stress / growth
    if re.search(r"\b(low stress|low-stress|less stressful)\b", txt):
        fields["stress_tolerance"] = 1
        confidence += 0.03
    if re.search(r"\b(challenge|challenging|learning|growth|grow)\b", txt):
        fields["growth_required"] = True
        confidence += 0.04

    # location simple extraction: look for "in X" patterns
    m = re.search(r"\b(in|at)\s+([A-Za-z\s]{3,30})", txt)
    if m:
        loc = m.group(2).strip()
        # crude cleanup (stopwords)
        if not any(word in loc for word in ["work","job","remote","home"]):
            fields["location"].append(loc)
            confidence += 0.03

    # contradictions detection (basic)
    if fields["remote"] is True and fields["location"]:
        # if user said remote AND location but also had onsite keywords, check
        if re.search(r"\b(onsite|on-site|in office|must be onsite)\b", txt):
            contradictions.append("remote=true vs explicit onsite requirement")
    if fields["growth_required"] and fields["stress_tolerance"] == 1:
        contradictions.append("growth_required=true vs low stress requirement")

    # ambiguity penalty
    if re.search(r"\b(maybe|probably|prefer|could be|might)\b", txt):
        confidence -= 0.08



    if sum(word in text.lower() for word in LOW_INTENT_WORDS) >= 2:
        confidence = max(confidence * 0.6, 0.25)
        notes.append("low_intent_language")
        # clamp confidence
        confidence = max(0.0, min(1.0, confidence))

    return {
        "intent": intent,
        "fields": fields,
        "contradictions": contradictions,
        "confidence": round(confidence, 3)
    }


