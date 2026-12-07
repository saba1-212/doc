"""Deterministic policy-pattern alerts and sensitive-data checks.

These rules are independent of the ML model: an alert may fire even when the
model predicts a different risk class. Alerts are prompts for human
inspection, not findings of non-compliance.
"""
import re

RULES = [
    {
        "id": "third_party_sale",
        "title": "Third-party data sale",
        "severity": "high",
        "pattern": r"\b(sell|sold|selling|sale of|rent|monetis|monetiz)\w*\b[^.]{0,80}\b(data|information)\b"
                   r"|\b(data|information)\b[^.]{0,80}\b(sold|sell|data brokers?)\b",
        "guidance": "Check whether personal data is sold or monetised, and whether consent is obtained.",
    },
    {
        "id": "liability_limitation",
        "title": "Liability limitation",
        "severity": "medium",
        "pattern": r"\b(no liability|not be liable|limitation of liability|liability\s+(of [\w ]+ )?is limited|"
                   r"disclaims? (all )?(warrant|liabilit|responsibilit)|in no event)\w*",
        "guidance": "Review caps and exclusions on liability for reasonableness.",
    },
    {
        "id": "auto_renewal",
        "title": "Automatic renewal",
        "severity": "medium",
        "pattern": r"\b(renews? automatically|automatic(ally)? renew\w*|auto-?renew\w*)",
        "guidance": "Confirm the notice period and cancellation process for renewals.",
    },
    {
        "id": "sensitive_data",
        "title": "Sensitive personal data",
        "severity": "high",
        "pattern": r"\b(health (records?|data|information)|biometric|genetic|social security|racial|"
                   r"ethnic origin|sexual orientation|religious beliefs?|political opinions?|criminal records?)\b",
        "guidance": "Special-category data usually needs explicit legal basis and extra safeguards.",
    },
    {
        "id": "cross_border",
        "title": "Cross-border data transfer",
        "severity": "medium",
        "pattern": r"\b(transferr?\w* (to|outside)[^.]{0,60}(countr|region|jurisdiction|eea|eu)\w*|"
                   r"international (data )?transfers?|other countries|any country)",
        "guidance": "Check transfer mechanisms (e.g. adequacy, standard contractual clauses).",
    },
    {
        "id": "subcontractors",
        "title": "Subcontractors / subprocessors",
        "severity": "low",
        "pattern": r"\b(sub-?contract\w*|sub-?processor\w*)",
        "guidance": "Check whether approval or notice is required before engaging subcontractors.",
    },
    {
        "id": "ip_assignment",
        "title": "Intellectual-property assignment",
        "severity": "medium",
        "pattern": r"\b(intellectual property[^.]{0,80}assign\w*|assign\w*[^.]{0,80}intellectual property|"
                   r"work made for hire|irrevocably assign\w*)",
        "guidance": "Check the scope of IP assignment, especially work outside the engagement.",
    },
    {
        "id": "advertising_tracking",
        "title": "Advertising / tracking",
        "severity": "medium",
        "pattern": r"\b(targeted advertising|behaviou?ral advertising|tracking (pixels?|technolog\w*)|"
                   r"track\w*[^.]{0,40}(across|third[- ]party) sites|advertis\w+ partners?)",
        "guidance": "Check opt-out options and consent for tracking and advertising.",
    },
    {
        "id": "unilateral_change",
        "title": "Unilateral changes without notice",
        "severity": "high",
        "pattern": r"\b(at any time without (prior )?notice|sole discretion|without notice)\b",
        "guidance": "Unilateral changes may be unenforceable or unfair; check notice obligations.",
    },
    {
        "id": "indefinite_retention",
        "title": "Indefinite data retention",
        "severity": "medium",
        "pattern": r"\b(retain\w*|store\w*|keep\w*)[^.]{0,60}\b(indefinitely|forever|permanently)\b",
        "guidance": "Retention should be limited to what is necessary for the stated purpose.",
    },
    {
        "id": "claims_waiver",
        "title": "Waiver of claims / class actions",
        "severity": "high",
        "pattern": r"\b(waives? (all|any)? ?(rights?|claims?)|class action)",
        "guidance": "Waivers of legal rights may be restricted by consumer-protection law.",
    },
]

for _r in RULES:
    _r["regex"] = re.compile(_r["pattern"], re.I)


def _snippet(text, start, end, radius=70):
    s, e = max(0, start - radius), min(len(text), end + radius)
    return ("…" if s > 0 else "") + re.sub(r"\s+", " ", text[s:e]).strip() + ("…" if e < len(text) else "")


def run_policy_rules(text):
    alerts = []
    for rule in RULES:
        matches = list(rule["regex"].finditer(text))
        if not matches:
            continue
        alerts.append({
            "id": rule["id"],
            "title": rule["title"],
            "severity": rule["severity"],
            "guidance": rule["guidance"],
            "match_count": len(matches),
            "snippets": [_snippet(text, m.start(), m.end()) for m in matches[:3]],
        })
    sev = {"high": 0, "medium": 1, "low": 2}
    return sorted(alerts, key=lambda a: (sev[a["severity"]], -a["match_count"]))


# ------------------------------------------------------------ sensitive data
SSN_RE = re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b")
CARD_RE = re.compile(r"\b(?:\d[ -]?){13,19}\b")
IBAN_RE = re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,4})?\b")


def _luhn_ok(digits):
    total, alt = 0, False
    for d in reversed(digits):
        n = int(d)
        if alt:
            n *= 2
            if n > 9:
                n -= 9
        total += n
        alt = not alt
    return total % 10 == 0


def _mask(value, keep=4):
    compact = re.sub(r"[\s-]", "", value)
    return "*" * max(0, len(compact) - keep) + compact[-keep:]


def find_sensitive_data(text):
    """Return masked findings; full values are never returned or stored."""
    findings = []
    for m in SSN_RE.finditer(text):
        findings.append({"type": "SSN-like number", "masked": _mask(m.group())})
    for m in CARD_RE.finditer(text):
        digits = re.sub(r"\D", "", m.group())
        if 13 <= len(digits) <= 19 and _luhn_ok(digits):
            findings.append({"type": "Payment card number", "masked": _mask(digits)})
    for m in IBAN_RE.finditer(text):
        findings.append({"type": "IBAN-like string", "masked": _mask(m.group())})
    # de-duplicate while preserving order
    seen, unique = set(), []
    for f in findings:
        key = (f["type"], f["masked"])
        if key not in seen:
            seen.add(key)
            unique.append(f)
    return unique[:20]
