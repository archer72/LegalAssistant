# app/ingestion/metadata_extractor.py
import re
from typing import Dict, List, Optional

_YEAR_RE = re.compile(r"\b(19|20)\d{2}\b")
_PARTY_VS_PARTY_RE = re.compile(r"\b([A-Z][\w&.\- ]{1,60}?)\s+v(?:s|\.s?\.?)\.?\s+([A-Z][\w&.\- ]{1,60}?)\b")
_SHORT_VS_RE = re.compile(r"\b([A-Z][\w&.\- ]{1,60}?)\s+vs\.?\s+([A-Z][\w&.\- ]{1,60}?)\b", re.I)
CITATION_PATTERNS = [
    re.compile(r"\bAIR\s*\d{4}\s*[A-Z]*\s*\d+\b", re.I),
    re.compile(r"\b\d{4}\s*\(\d+\)\s*SCC\s*\d+\b", re.I),
    re.compile(r"\b\d{4}\s*SCC\s*\d+\b", re.I),
    re.compile(r"\b\d{4}\s*SCR\s*\d+\b", re.I),
    re.compile(r"\b\d{4}\s*CriLJ\s*\d+\b", re.I),
]
_SECTION_RE = re.compile(
    r"\b(?:(?P<statute>IPC|Indian Penal Code|CrPC|CPC|Evidence Act|GST Act|Companies Act|Income Tax Act|Constitution)[\s:,]*)?"
    r"(?:(?:Section|Sec\.|s\.)\s*(?P<section>\d+[A-Za-z0-9\-\(\)]*))",
    re.I,
)
_ARTICLE_RE = re.compile(r"\bArticle\s+(\d+[A-Za-z0-9\-\(\)]*)\b", re.I)

def extract_title(text: str) -> Optional[str]:
    if not text:
        return None
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if not lines:
        return None
    for line in lines[:6]:
        if len(line) < 200:
            # prefer short first lines
            return line
    return lines[0]

def extract_author(text: str) -> Optional[str]:
    if not text:
        return None
    for line in text.splitlines()[:60]:
        low = line.lower()
        if "author" in low or "bench" in low or "coram" in low or line.lower().startswith("by "):
            return line.strip()[:200]
    return None

def extract_year(text: str) -> Optional[int]:
    if not text:
        return None
    found = [int(m.group(0)) for m in _YEAR_RE.finditer(text)]
    filtered = [y for y in found if 1800 < y < 2100]
    return filtered[-1] if filtered else None

def extract_case_citations(text: str) -> List[str]:
    citations = set()
    for pat in CITATION_PATTERNS:
        for m in pat.finditer(text):
            citations.add(m.group(0).strip())
    for m in _PARTY_VS_PARTY_RE.finditer(text):
        citations.add(f"{m.group(1).strip()} v. {m.group(2).strip()}")
    for m in _SHORT_VS_RE.finditer(text):
        citations.add(f"{m.group(1).strip()} v. {m.group(2).strip()}")
    return sorted(citations)

def extract_legal_sections(text: str) -> List[str]:
    tags = set()
    for m in _SECTION_RE.finditer(text):
        statute = (m.group("statute") or "").strip()
        section = (m.group("section") or "").strip()
        if statute:
            tags.add(f"{statute}: {section}")
        else:
            tags.add(f"Section {section}")
    for m in _ARTICLE_RE.finditer(text):
        tags.add(f"Article {m.group(1)}")
    for m in re.finditer(r"\b(IPC|CrPC|CPC)\s*(\d+[A-Za-z0-9\-\(\)]*)\b", text, re.I):
        tags.add(f"{m.group(1).upper()}: {m.group(2)}")
    return sorted(tags)

def extract_metadata(text: str, source: str = "") -> Dict:
    return {
        "source": source,
        "title": extract_title(text),
        "author": extract_author(text),
        "year": extract_year(text),
        "case_citations": extract_case_citations(text),
        "legal_sections": extract_legal_sections(text),
    }

