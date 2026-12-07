"""Transparent, rule-based priority assessment. An estimate, never a verification."""
import re

from config import PRIORITIES

CRITICAL = [r"live wire", r"exposed (?:live )?wir", r"fallen (?:power|electric)", r"electrocut",
            r"gas leak", r"collaps", r"open manhole", r"sparking", r"contaminat", r"on fire"]
HIGH = [r"accident", r"injur", r"danger", r"hazard", r"unsafe", r"flood", r"sewage",
        r"no water", r"burst", r"very dark", r"completely dark", r"fell\b", r"skid"]
MODERATE = [r"pothole", r"overflow", r"leak", r"broken", r"block", r"garbage", r"waterlog",
            r"not working", r"damage", r"stagnant", r"smell"]
SENSITIVE = [r"school", r"hospital", r"clinic", r"market", r"bus stop", r"junction",
             r"main road", r"station"]
RECURRING = [r"again", r"every (?:day|week|time|monsoon)", r"for (?:\w+ )?(?:days|weeks|months)",
             r"repeated", r"still not", r"since"]
ESSENTIAL = {"Water Supply", "Streetlight and Electricity", "Drainage and Waterlogging"}


def _found(patterns, text):
    hits = []
    for p in patterns:
        m = re.search(r"\b" + p + r"\w*", text)
        if m:
            hits.append(m.group(0))
    return hits


def assess(title: str, description: str, category: str, location: str = "",
           related_count: int = 0, ai_priority: str | None = None) -> dict:
    text = f"{title} {description}".lower()
    score, reasons = 0, []
    critical = _found(CRITICAL, text)
    high = _found(HIGH, text)
    if critical:
        score += 6
        reasons.append(f"describes a potentially serious hazard ({', '.join(critical[:3])})")
    if high:
        score += 3
        reasons.append(f"mentions safety or service risk ({', '.join(high[:3])})")
    if _found(MODERATE, text):
        score += 2
        reasons.append("describes a fault needing maintenance")
    if category in ESSENTIAL:
        score += 1
        reasons.append("affects an essential public service")
    if _found(SENSITIVE, f"{text} {location.lower()}"):
        score += 1
        reasons.append("is near a busy or sensitive location")
    if _found(RECURRING, text):
        score += 1
        reasons.append("is described as ongoing or recurring")
    if related_count:
        score += min(related_count, 2)
        reasons.append(f"has {related_count} similar report(s) on record")

    level = 2 if score >= 4 else 1 if score >= 2 else 0
    if critical:  # Critical is reserved for described serious hazards, never volume alone.
        level = 3 if score >= 7 else 2
    if ai_priority in PRIORITIES and PRIORITIES.index(ai_priority) > level:
        level = PRIORITIES.index(ai_priority)
        reasons.append(f"the AI analysis suggested {ai_priority}")
    why = "; ".join(reasons) if reasons else "no urgency indicators were found in the text"
    return {"priority": PRIORITIES[level], "score": score,
            "reason": f"{PRIORITIES[level]} (estimate): the report {why}."
                      if not why.startswith("no ") else f"{PRIORITIES[level]} (estimate): {why}."}
