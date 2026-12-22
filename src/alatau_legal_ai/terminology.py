"""Deterministic lookup and literal phrase consistency checks."""
from __future__ import annotations

import json
import re
import unicodedata
from importlib.resources import files
from typing import Any

from .documents import validate_text

LANGUAGES = ("en", "ru", "kk")


def load_glossary() -> list[dict[str, Any]]:
    return json.loads(files("alatau_legal_ai").joinpath("data/glossary.json").read_text(encoding="utf-8"))["entries"]


def _normalize(value: str) -> str:
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def language_code(language: str) -> str:
    language = language.lower()
    if language == "kz":
        language = "kk"
    if language not in LANGUAGES:
        raise ValueError("Language must be en, ru or kk (kz is accepted as an alias).")
    return language


def lookup_term(query: str, language: str | None = None) -> list[dict[str, Any]]:
    """Look up case-insensitive exact terms or substrings across all languages."""
    query = _normalize(query)
    if not query or len(query) > 200:
        raise ValueError("Query must contain 1–200 characters.")
    langs = (language_code(language),) if language else LANGUAGES
    found = []
    for entry in load_glossary():
        candidates = [entry["id"]]
        for lang in langs:
            candidates.extend([entry["preferred"][lang], *entry["alternatives"][lang]])
        if any(query in _normalize(candidate) for candidate in candidates):
            found.append(entry)
    return found


def _phrase_pattern(phrase: str) -> re.Pattern:
    body = r"\s+".join(re.escape(part) for part in phrase.split())
    return re.compile(r"(?<!\w)" + body + r"(?!\w)", re.IGNORECASE)


def check_terminology(text: str, language: str) -> list[dict[str, Any]]:
    validate_text(text)
    language = language_code(language)
    findings = []
    for entry in load_glossary():
        for alternative in entry["alternatives"][language]:
            for match in _phrase_pattern(alternative).finditer(text):
                findings.append({"code": "TERM_VARIANT", "severity": "review",
                                 "line": text.count("\n", 0, match.start()) + 1,
                                 "term_id": entry["id"], "observed": match.group(),
                                 "suggested": entry["preferred"][language],
                                 "message": "Review against the illustrative glossary; context may justify this variant."})
    return sorted(findings, key=lambda item: (item["line"], item["term_id"]))
