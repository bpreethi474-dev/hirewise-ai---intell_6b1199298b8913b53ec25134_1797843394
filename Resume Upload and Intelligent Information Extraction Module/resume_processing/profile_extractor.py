"""Evidence-based candidate profile structuring (Subtask 2.2.2).

Converts preprocessed resume text into a typed `CandidateProfile` JSON schema
without fabricating missing details or extracting protected characteristics
(age, gender, religion, ethnicity, marital status, nationality, DOB, photo).
"""

from __future__ import annotations

import re
from uuid import uuid4

from .schemas import (
    CandidateProfile,
    EducationEntry,
    ExperienceEntry,
    ExtractionStatus,
    ProjectEntry,
)
from .text_preprocessor import preprocess_resume_text, split_into_sections

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")

# Match phone numbers containing 10 to 15 digits without matching year ranges.
PHONE_CANDIDATE_RE = re.compile(
    r"(?<!\d)(?:\+?\d{1,3}[\s.\-]?)?(?:\(?\d{2,5}\)?[\s.\-]?)?\d{3,5}[\s.\-]?\d{3,5}(?!\d)"
)
YEAR_RANGE_RE = re.compile(
    r"\b(?:19|20)\d{2}\s*(?:[-–—]|to)\s*(?:(?:19|20)\d{2}|present|current|ongoing|now)\b",
    re.IGNORECASE,
)
MONTH_YEAR_RANGE_RE = re.compile(
    r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+(?:19|20)\d{2}"
    r"\s*(?:[-–—]|to)\s*"
    r"(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+(?:19|20)\d{2}|present|current|ongoing|now)\b",
    re.IGNORECASE,
)
SINGLE_YEAR_RE = re.compile(r"\b((?:19|20)\d{2})\b")
GPA_RE = re.compile(
    r"\b(?:cgpa|gpa|grade|score)\s*[:\-]?\s*(\d{1,2}(?:\.\d{1,2})?(?:\s*/\s*(?:4(?:\.0+)?|5(?:\.0+)?|10(?:\.0+)?|100))?)\b",
    re.IGNORECASE,
)
PERCENT_RE = re.compile(r"\b(\d{2}(?:\.\d{1,2})?\s*%)")

DEGREE_KEYWORDS_RE = re.compile(
    r"\b("
    r"ph\.?\s*d\.?|doctorate|master(?:'s)?|m\.?\s*tech|m\.?\s*sc|m\.?\s*s\.?|mba|mca|m\.?\s*e\.?|"
    r"bachelor(?:'s)?|b\.?\s*tech|b\.?\s*sc|b\.?\s*s\.?|b\.?\s*e\.?|bca|b\.?\s*com|b\.?\s*a\.?|"
    r"diploma|associate(?:'s)?|high school|secondary|hsc|ssc|intermediate"
    r")\b",
    re.IGNORECASE,
)

# Titles/noise lines that should never be treated as a candidate name.
NON_NAME_WORDS = frozenset(
    {
        "resume",
        "curriculum",
        "vitae",
        "cv",
        "profile",
        "bio",
        "summary",
        "objective",
        "contact",
        "information",
        "details",
        "page",
        "linkedin",
        "github",
        "portfolio",
        "email",
        "phone",
        "mobile",
        "tel",
        "address",
        "location",
        "dob",
        "gender",
        "male",
        "female",
    }
)

# Curated technical skills catalog for canonical extraction and project tech tagging.
KNOWN_SKILLS: tuple[str, ...] = (
    "Python",
    "Java",
    "JavaScript",
    "TypeScript",
    "C++",
    "C#",
    "C",
    "Go",
    "Rust",
    "Ruby",
    "PHP",
    "Swift",
    "Kotlin",
    "Scala",
    "SQL",
    "NoSQL",
    "HTML",
    "HTML5",
    "CSS",
    "CSS3",
    "Tailwind CSS",
    "Bootstrap",
    "React",
    "Next.js",
    "Angular",
    "Vue.js",
    "Node.js",
    "Express",
    "Express.js",
    "FastAPI",
    "Flask",
    "Django",
    "Spring Boot",
    "ASP.NET",
    "GraphQL",
    "REST API",
    "RESTful API",
    "PostgreSQL",
    "MySQL",
    "SQLite",
    "MongoDB",
    "Redis",
    "Elasticsearch",
    "Oracle",
    "Firebase",
    "Supabase",
    "Docker",
    "Kubernetes",
    "AWS",
    "Azure",
    "GCP",
    "Google Cloud",
    "Terraform",
    "CI/CD",
    "GitHub Actions",
    "Jenkins",
    "Git",
    "GitHub",
    "GitLab",
    "Linux",
    "Pandas",
    "NumPy",
    "SciPy",
    "Scikit-learn",
    "TensorFlow",
    "PyTorch",
    "Keras",
    "Hugging Face",
    "NLP",
    "LLM",
    "LangChain",
    "LangGraph",
    "Google Gemini",
    "Gemini",
    "OpenAI",
    "PyPDF",
    "python-docx",
    "Power BI",
    "Tableau",
    "Excel",
    "Spark",
    "Hadoop",
    "Airflow",
    "Kafka",
    "Vite",
    "Webpack",
    "Pytest",
    "Jest",
    "Cypress",
    "Selenium",
    "Agile",
    "Scrum",
    "JIRA",
    "Figma",
    "Machine Learning",
    "Deep Learning",
    "Data Analysis",
    "Data Science",
    "Computer Vision",
    "Microservices",
)

# Short/ambiguous tokens require exact case or strict boundaries to avoid false positives.
_CASE_SENSITIVE_SHORT_SKILLS = frozenset({"C", "Go", "R"})
_URL_RE = re.compile(r"https?://|www\.|linkedin\.com|github\.com", re.IGNORECASE)
_SKILL_CATEGORY_PREFIX_RE = re.compile(r"^[A-Za-z][A-Za-z0-9 &/\-]{1,32}:\s*")
_DATE_OR_LABEL_RE = re.compile(
    r"^(?:phone|mobile|tel|email|e-mail|address|location|dob|date of birth|gender|religion|nationality|marital status)\s*[:\-]",
    re.IGNORECASE,
)


def _extract_email(text: str) -> str | None:
    match = EMAIL_RE.search(text)
    return match.group(0) if match else None


def _extract_phone(text: str) -> str | None:
    # Avoid matching date ranges inside experience sections by scanning header first.
    for candidate in PHONE_CANDIDATE_RE.finditer(text):
        raw = candidate.group(0).strip()
        if YEAR_RANGE_RE.fullmatch(raw):
            continue
        digits = re.sub(r"\D", "", raw)
        if 10 <= len(digits) <= 15:
            # Reject concatenated year pairs like "2020 2024".
            if len(digits) == 8:
                continue
            return raw
    return None


def _is_plausible_name(line: str) -> bool:
    stripped = line.strip()
    if not stripped or len(stripped) > 60:
        return False
    if stripped.startswith("- ") or "|" in stripped:
        return False
    if EMAIL_RE.search(stripped) or _URL_RE.search(stripped):
        return False
    if _DATE_OR_LABEL_RE.match(stripped):
        return False
    if any(char.isdigit() for char in stripped):
        return False
    # Allow letters, spaces, dots, hyphens, and apostrophes.
    if not re.fullmatch(r"[A-Za-z][A-Za-z .'\-]*", stripped):
        return False
    words = [w.strip(".").lower() for w in stripped.split() if w.strip(".")]
    if not (1 <= len(words) <= 5):
        return False
    if any(w in NON_NAME_WORDS for w in words):
        return False
    # Avoid single generic words unless clearly header-only? Single-word names exist,
    # but require at least 2 words for high confidence unless capitalized.
    if len(words) == 1 and len(words[0]) < 3:
        return False
    return True


def _extract_name(header_text: str) -> str | None:
    for line in header_text.splitlines()[:6]:
        if _is_plausible_name(line):
            cleaned = re.sub(r"\s+", " ", line.strip())
            if cleaned.isupper():
                return cleaned.title()
            return cleaned
    return None


def _dedupe_preserve_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        key = item.lower().strip()
        if not key or key in seen:
            continue
        seen.add(key)
        result.append(item.strip())
    return result


def _match_known_skills(text: str) -> list[str]:
    found: list[str] = []
    for skill in KNOWN_SKILLS:
        flags = 0 if skill in _CASE_SENSITIVE_SHORT_SKILLS else re.IGNORECASE
        escaped = re.escape(skill)
        pattern = rf"(?<![A-Za-z0-9+#]){escaped}(?![A-Za-z0-9+#])"
        if re.search(pattern, text, flags):
            # For single-letter "C", require not followed by "." (e.g., "C.V." or middle initial).
            if skill == "C" and not re.search(r"(?<![A-Za-z0-9])C(?![A-Za-z0-9.#])", text):
                continue
            found.append(skill)
    return found


def _extract_skills(skills_section: str, full_text: str) -> list[str]:
    extracted: list[str] = []
    if skills_section:
        for line in skills_section.splitlines():
            cleaned_line = line.lstrip("- ").strip()
            if not cleaned_line:
                continue
            cleaned_line = _SKILL_CATEGORY_PREFIX_RE.sub("", cleaned_line)
            for token in re.split(r"[,;|/•]", cleaned_line):
                skill = token.strip(" .-")
                if skill and 1 <= len(skill) <= 40:
                    extracted.append(skill)

    # Supplement with canonical technical skills explicitly present in the resume text.
    extracted.extend(_match_known_skills(full_text))
    return _dedupe_preserve_order(extracted)


def _split_entries(section_text: str) -> list[str]:
    """Group section lines into logical entries separated by blank lines."""
    if not section_text.strip():
        return []
    blocks = [block.strip() for block in re.split(r"\n\s*\n", section_text) if block.strip()]
    if len(blocks) > 1:
        return blocks

    # Fallback: split when a new non-bullet header line starts after bullets.
    entries: list[str] = []
    current: list[str] = []
    seen_bullet = False
    for line in section_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        is_bullet = stripped.startswith("- ")
        if not is_bullet and current and seen_bullet:
            entries.append("\n".join(current))
            current = [stripped]
            seen_bullet = False
            continue
        current.append(stripped)
        if is_bullet:
            seen_bullet = True
    if current:
        entries.append("\n".join(current))
    return entries


def _extract_education(education_section: str) -> list[EducationEntry]:
    if not education_section.strip():
        return []

    raw_entries = _split_entries(education_section)
    # If single block has multiple independent degree lines without blank lines, split per line.
    if len(raw_entries) == 1 and len(raw_entries[0].splitlines()) > 1:
        lines = [line.lstrip("- ").strip() for line in raw_entries[0].splitlines() if line.strip()]
        degree_line_count = sum(1 for line in lines if DEGREE_KEYWORDS_RE.search(line))
        if degree_line_count > 1:
            raw_entries = lines

    results: list[EducationEntry] = []
    for block in raw_entries:
        lines = [line.lstrip("- ").strip() for line in block.splitlines() if line.strip()]
        flat = " | ".join(lines)

        degree: str | None = None
        institution: str | None = None
        for line in lines:
            if "|" in line:
                parts = [p.strip() for p in line.split("|") if p.strip()]
                for part in parts:
                    if degree is None and DEGREE_KEYWORDS_RE.search(part):
                        degree = part
                    elif institution is None and not SINGLE_YEAR_RE.fullmatch(part) and not GPA_RE.search(part):
                        institution = part
                continue
            if degree is None and DEGREE_KEYWORDS_RE.search(line):
                degree = line
            elif institution is None and not SINGLE_YEAR_RE.fullmatch(line) and not GPA_RE.search(line):
                institution = line

        year_match = MONTH_YEAR_RANGE_RE.search(flat) or YEAR_RANGE_RE.search(flat) or SINGLE_YEAR_RE.search(flat)
        year = year_match.group(0).strip() if year_match else None

        gpa_match = GPA_RE.search(flat)
        gpa: str | None = None
        if gpa_match:
            gpa = gpa_match.group(1).strip()
        else:
            pct_match = PERCENT_RE.search(flat)
            if pct_match:
                gpa = pct_match.group(1).strip()

        results.append(
            EducationEntry(
                degree=degree,
                institution=institution,
                year=year,
                gpa=gpa,
                raw_text=block,
            )
        )
    return results


def _extract_certifications(cert_section: str) -> list[str]:
    if not cert_section.strip():
        return []
    items: list[str] = []
    for line in cert_section.splitlines():
        cleaned = line.lstrip("- ").strip()
        if cleaned:
            items.append(cleaned)
    return _dedupe_preserve_order(items)


def _extract_duration(text: str) -> str | None:
    match = MONTH_YEAR_RANGE_RE.search(text) or YEAR_RANGE_RE.search(text)
    return match.group(0).strip() if match else None


def _extract_experience(experience_section: str) -> list[ExperienceEntry]:
    if not experience_section.strip():
        return []

    entries: list[ExperienceEntry] = []
    for block in _split_entries(experience_section):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue

        header_lines = [l for l in lines if not l.startswith("- ")]
        highlights = [l.lstrip("- ").strip() for l in lines if l.startswith("- ")]

        role: str | None = None
        company: str | None = None
        duration = _extract_duration("\n".join(header_lines) or block)

        if header_lines:
            first_line = header_lines[0]
            # Strip trailing duration from header line when parsing role/company.
            cleaned_first = first_line
            if duration:
                cleaned_first = cleaned_first.replace(duration, "").strip(" |,-")

            if "|" in cleaned_first:
                parts = [p.strip() for p in cleaned_first.split("|") if p.strip()]
                role = parts[0] if parts else None
                company = parts[1] if len(parts) > 1 else None
            elif " - " in cleaned_first:
                parts = [p.strip() for p in cleaned_first.split(" - ") if p.strip()]
                role = parts[0] if parts else None
                company = parts[1] if len(parts) > 1 else None
            elif " at " in cleaned_first.lower():
                split_at = re.split(r"\s+at\s+", cleaned_first, maxsplit=1, flags=re.IGNORECASE)
                role = split_at[0].strip() or None
                company = split_at[1].strip() if len(split_at) > 1 and split_at[1].strip() else None
            else:
                role = cleaned_first or None

            if company is None and len(header_lines) > 1:
                second = header_lines[1]
                if duration:
                    second = second.replace(duration, "").strip(" |,-")
                if second:
                    company = second

        entries.append(
            ExperienceEntry(
                role=role,
                company=company,
                duration=duration,
                highlights=highlights,
                raw_text=block,
            )
        )
    return entries


def _extract_projects(projects_section: str) -> list[ProjectEntry]:
    if not projects_section.strip():
        return []

    entries: list[ProjectEntry] = []
    for block in _split_entries(projects_section):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue

        first_line = lines[0].lstrip("- ").strip()
        name = first_line
        rest_parts = [l.lstrip("- ").strip() for l in lines[1:] if l.lstrip("- ").strip()]

        if "|" in first_line:
            parts = [p.strip() for p in first_line.split("|") if p.strip()]
            name = parts[0] if parts else first_line
            if len(parts) > 1:
                rest_parts = parts[1:] + rest_parts
        elif ":" in first_line and len(first_line.split(":", 1)[0]) <= 50:
            left, right = first_line.split(":", 1)
            name = left.strip()
            if right.strip():
                rest_parts = [right.strip()] + rest_parts

        description = " ".join(rest_parts).strip() or None
        technologies = _dedupe_preserve_order(_match_known_skills(block))

        entries.append(
            ProjectEntry(
                name=name or None,
                description=description,
                technologies=technologies,
                raw_text=block,
            )
        )
    return entries


def extract_candidate_profile(
    cleaned_or_raw_text: str,
    *,
    source_file_name: str,
    candidate_id: str | None = None,
    upstream_warnings: list[str] | None = None,
) -> CandidateProfile:
    """Structure resume text into a validated `CandidateProfile` without inventing fields."""
    cleaned_text = preprocess_resume_text(cleaned_or_raw_text)
    sections = split_into_sections(cleaned_text)
    header_text = sections.get("header", "")

    name = _extract_name(header_text)
    email = _extract_email(header_text) or _extract_email(cleaned_text)
    phone = _extract_phone(header_text)
    skills = _extract_skills(sections.get("skills", ""), cleaned_text)
    education = _extract_education(sections.get("education", ""))
    certifications = _extract_certifications(sections.get("certifications", ""))
    experience = _extract_experience(sections.get("experience", ""))
    projects = _extract_projects(sections.get("projects", ""))

    warnings: list[str] = list(upstream_warnings or [])
    if name is None:
        warnings.append("name_not_detected")
    if email is None:
        warnings.append("email_not_detected")
    if phone is None:
        warnings.append("phone_not_detected")
    if not skills:
        warnings.append("skills_not_detected")
    if not education:
        warnings.append("education_section_missing")
    if not experience:
        warnings.append("experience_section_missing")

    core_populated = sum(
        bool(value) for value in (name, email, phone, skills, education, experience)
    )
    if core_populated == 0:
        extraction_status: ExtractionStatus = "failed"
        warnings.append("no_structured_fields_detected")
    elif warnings:
        extraction_status = "partial"
    else:
        extraction_status = "success"

    return CandidateProfile(
        candidate_id=candidate_id or uuid4().hex,
        name=name,
        email=email,
        phone=phone,
        skills=skills,
        education=education,
        experience=experience,
        certifications=certifications,
        projects=projects,
        source_file_name=source_file_name,
        extraction_status=extraction_status,
        extraction_mode="deterministic",
        warnings=_dedupe_preserve_order(warnings),
    )
