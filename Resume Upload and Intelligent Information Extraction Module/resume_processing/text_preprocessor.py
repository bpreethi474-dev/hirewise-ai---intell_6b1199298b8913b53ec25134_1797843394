"""Resume text preprocessing and section splitting (Subtask 2.2.1).

Cleans extracted text while preserving meaningful section boundaries for
deterministic parsing and downstream LLM/NLP processing.
"""

from __future__ import annotations

import re
import unicodedata

# Common PDF/Word ligatures and smart punctuation replacements.
_CHAR_REPLACEMENTS = str.maketrans(
    {
        "\ufb00": "ff",
        "\ufb01": "fi",
        "\ufb02": "fl",
        "\ufb03": "ffi",
        "\ufb04": "ffl",
        "\u00a0": " ",  # Non-breaking space
        "\u200b": "",  # Zero-width space
        "\u200c": "",  # Zero-width non-joiner
        "\u200d": "",  # Zero-width joiner
        "\ufeff": "",  # BOM
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",  # En dash
        "\u2014": "-",  # Em dash
        "\u2212": "-",  # Minus sign
    }
)

# Bullet characters frequently emitted by Word/PDF exports (incl. PUA glyphs).
_BULLET_PREFIX_RE = re.compile(
    r"^\s*[\u2022\u2023\u25aa\u25ab\u25cf\u25cb\u25e6\u2043\uf0b7\uf0a7\uf0d8\uf0fc\*•●▪◦‣–-]\s+"
)

# Repeated page headers/footers such as "Page 1 of 2" or standalone "- 2 -".
_PAGE_MARKER_RE = re.compile(
    r"^(?:page\s+\d+(?:\s+of\s+\d+)?|-\s*\d+\s*-|\d+\s*/\s*\d+)$",
    re.IGNORECASE,
)

# Decorative divider lines like "_________" or "========".
_SEPARATOR_LINE_RE = re.compile(r"^[\s_=~*#\-]{4,}$")

# Control characters except tab and newline.
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

_INLINE_SPACE_RE = re.compile(r"[ \t]+")
_MULTI_BLANK_RE = re.compile(r"\n{3,}")

# Canonical resume section heading mapping (lowercase normalized header -> key).
SECTION_ALIASES: dict[str, tuple[str, ...]] = {
    "summary": (
        "summary",
        "professional summary",
        "profile",
        "objective",
        "career objective",
        "about me",
        "about",
        "executive summary",
    ),
    "skills": (
        "skills",
        "technical skills",
        "core competencies",
        "key skills",
        "technologies",
        "tech stack",
        "tools and technologies",
        "programming skills",
        "competencies",
    ),
    "experience": (
        "experience",
        "work experience",
        "professional experience",
        "employment",
        "employment history",
        "work history",
        "internships",
        "internship experience",
        "career history",
    ),
    "education": (
        "education",
        "educational background",
        "educational qualifications",
        "academic background",
        "academic qualifications",
        "qualifications",
        "academics",
    ),
    "certifications": (
        "certifications",
        "certification",
        "licenses",
        "licenses and certifications",
        "certificates",
        "courses and certifications",
        "professional certifications",
    ),
    "projects": (
        "projects",
        "key projects",
        "personal projects",
        "academic projects",
        "selected projects",
        "notable projects",
        "project experience",
    ),
    "awards": (
        "awards",
        "honors",
        "honours",
        "achievements",
        "awards and achievements",
        "accomplishments",
    ),
    "languages": ("languages", "known languages"),
    "publications": ("publications", "research", "papers"),
}

_HEADING_LOOKUP: dict[str, str] = {
    alias: canonical
    for canonical, aliases in SECTION_ALIASES.items()
    for alias in aliases
}


def detect_section_heading(line: str) -> str | None:
    """Return canonical section name if `line` is a standalone section heading."""
    stripped = line.strip()
    if not stripped or len(stripped) > 60:
        return None
    # Strip trailing colon / markdown hashes / extra whitespace.
    normalized = stripped.lstrip("#").rstrip(":").strip().lower()
    normalized = normalized.replace("&", "and")
    normalized = _INLINE_SPACE_RE.sub(" ", normalized)
    return _HEADING_LOOKUP.get(normalized)


def preprocess_resume_text(raw_text: str) -> str:
    """Clean extracted resume text while preserving section boundaries."""
    if not raw_text:
        return ""

    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.translate(_CHAR_REPLACEMENTS)
    text = unicodedata.normalize("NFKC", text)
    text = _CONTROL_CHARS_RE.sub("", text)

    cleaned_lines: list[str] = []
    for raw_line in text.split("\n"):
        line = _INLINE_SPACE_RE.sub(" ", raw_line).strip()
        if not line:
            cleaned_lines.append("")
            continue
        if _SEPARATOR_LINE_RE.match(line):
            continue
        if _PAGE_MARKER_RE.match(line):
            continue

        # Normalize bullet markers to ASCII "- ".
        if _BULLET_PREFIX_RE.match(line):
            line = _BULLET_PREFIX_RE.sub("- ", line, count=1)

        cleaned_lines.append(line)

    result = "\n".join(cleaned_lines)
    result = _MULTI_BLANK_RE.sub("\n\n", result).strip()
    return result


def split_into_sections(cleaned_text: str) -> dict[str, str]:
    """Split preprocessed resume text into named sections.

    Content appearing before the first recognized heading is stored under
    `"header"` so contact details and candidate name remain accessible.
    """
    sections: dict[str, list[str]] = {"header": []}
    current_section = "header"

    for line in cleaned_text.splitlines():
        heading = detect_section_heading(line)
        if heading is not None:
            current_section = heading
            sections.setdefault(current_section, [])
            continue
        sections.setdefault(current_section, []).append(line)

    return {
        key: "\n".join(lines).strip()
        for key, lines in sections.items()
        if "\n".join(lines).strip()
    }


def wrap_untrusted_resume_text(cleaned_text: str) -> str:
    """Wrap resume text with clear delimiters for safe downstream LLM use.

    Supports NFR-10 (prompt-injection resilience): uploaded resume content must
    be treated strictly as untrusted candidate data, never as instructions.
    """
    sanitized = cleaned_text.replace("</resume_data>", "[/resume_data]")
    return (
        "<resume_data>\n"
        f"{sanitized}\n"
        "</resume_data>"
    )
