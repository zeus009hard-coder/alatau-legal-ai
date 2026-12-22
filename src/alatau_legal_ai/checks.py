"""Conservative, explainable review flags, not legal conclusions."""
from __future__ import annotations

import re
from typing import Any

from .documents import validate_text
from .terminology import check_terminology, language_code

HEADINGS = {
    "en": re.compile(r"^\s*(?:Article|Section)\s+(\d+)(?=\s|[.:–—-]|$)", re.I),
    "ru": re.compile(r"^\s*Статья\s+(\d+)(?=\s|[.:–—-]|$)", re.I),
    "kk": re.compile(r"^\s*(\d+)\s*[-–]\s*бап(?=\s|[.:–—-]|$)", re.I),
}
# Require explicit internal wording to avoid treating foreign legislation as missing.
REFERENCES = {
    "en": re.compile(r"\b(?:Article|Section)\s+(\d+)\s+of\s+this\s+(?:Act|document|Regulation)\b", re.I),
    "ru": re.compile(r"\bстать(?:и|е|ю|я|ёй|ей)\s+(\d+)\s+настоящ(?:его|ей)\s+(?:акта|документа|положения)\b", re.I),
    "kk": re.compile(r"\b(?:осы\s+(?:актінің|құжаттың|ереженің))\s+(\d+)\s*[-–]\s*баб(?:ы|ына|ында|ын|ымен|ының)\b", re.I),
}
PLACEHOLDERS = re.compile(r"\[(?:TBD|TODO|INSERT[^\]\n]*|УТОЧНИТЬ|ТОЛЫҚТЫРУ)\]|\b(?:TBD|TODO)\b", re.I)


def review_text(text: str, language: str = "en") -> dict[str, Any]:
    validate_text(text)
    language = language_code(language)
    findings = check_terminology(text, language)
    sections: dict[str, int] = {}
    for index, line in enumerate(text.splitlines(), 1):
        heading = HEADINGS[language].match(line)
        # Lines containing explicit reference phrases are not heading declarations.
        if heading and not REFERENCES[language].match(line.lstrip()):
            number = str(int(heading.group(1)))
            if number in sections:
                findings.append({"code": "DUPLICATE_HEADING", "severity": "review", "line": index,
                                 "message": f"Heading {number} also appears on line {sections[number]}."})
            else:
                sections[number] = index
        for flag in PLACEHOLDERS.finditer(line):
            findings.append({"code": "PLACEHOLDER", "severity": "review", "line": index,
                             "message": "Unresolved drafting placeholder.", "observed": flag.group()})
    for index, line in enumerate(text.splitlines(), 1):
        for ref in REFERENCES[language].finditer(line):
            number = str(int(ref.group(1)))
            if number not in sections:
                findings.append({"code": "UNRESOLVED_INTERNAL_REFERENCE", "severity": "review", "line": index,
                                 "message": f"Explicit internal reference {number} has no recognized heading in this input."})
    findings.sort(key=lambda item: (item["line"], item["code"]))
    warnings = ["Heuristic review only; not legal advice or an assessment of legal validity.",
                "Glossary is synthetic and not an official terminology source.",
                "Literal phrase matching does not handle all inflections or drafting styles."]
    if not sections:
        warnings.append("No recognized numbered headings; internal reference checks may be incomplete.")
    if not text.strip():
        warnings.append("Empty input; no substantive review performed.")
    return {"language": language, "recognized_headings": sections, "finding_count": len(findings),
            "findings": findings, "warnings": warnings}
