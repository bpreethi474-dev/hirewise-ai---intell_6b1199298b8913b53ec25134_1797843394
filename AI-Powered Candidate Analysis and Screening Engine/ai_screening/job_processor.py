"""Job description processing & requirement extraction (Task 3.1.1).

Extracts structured role title, required/preferred skills, educational
qualifications, experience level/years, responsibilities, and selection
criteria from a supplied job description. Handles missing/ambiguous fields
gracefully without fabricating unsupported requirements.
"""

from __future__ import annotations

import re

from .schemas import JobDescriptionInput, JobRequirements

# Canonical skill vocabulary & aliases for transparent, deterministic extraction
SKILL_ALIASES: dict[str, str] = {
    "py": "Python",
    "python": "Python",
    "python3": "Python",
    "js": "JavaScript",
    "javascript": "JavaScript",
    "ts": "TypeScript",
    "typescript": "TypeScript",
    "react": "React",
    "reactjs": "React",
    "react.js": "React",
    "next.js": "Next.js",
    "nextjs": "Next.js",
    "vite": "Vite",
    "tailwind": "Tailwind CSS",
    "tailwind css": "Tailwind CSS",
    "tailwindcss": "Tailwind CSS",
    "html": "HTML",
    "css": "CSS",
    "node": "Node.js",
    "nodejs": "Node.js",
    "node.js": "Node.js",
    "express": "Express.js",
    "fastapi": "FastAPI",
    "flask": "Flask",
    "django": "Django",
    "rest": "REST APIs",
    "rest api": "REST APIs",
    "rest apis": "REST APIs",
    "restful": "REST APIs",
    "graphql": "GraphQL",
    "sql": "SQL",
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "mysql": "MySQL",
    "sqlite": "SQLite",
    "mongodb": "MongoDB",
    "redis": "Redis",
    "git": "Git",
    "github": "GitHub",
    "docker": "Docker",
    "k8s": "Kubernetes",
    "kubernetes": "Kubernetes",
    "aws": "AWS",
    "gcp": "GCP",
    "azure": "Azure",
    "ci/cd": "CI/CD",
    "pytest": "Pytest",
    "unit testing": "Unit Testing",
    "langchain": "LangChain",
    "langgraph": "LangGraph",
    "gemini": "Google Gemini",
    "google gemini": "Google Gemini",
    "llm": "LLMs",
    "llms": "LLMs",
    "nlp": "NLP",
    "machine learning": "Machine Learning",
    "ml": "Machine Learning",
    "deep learning": "Deep Learning",
    "data analysis": "Data Analysis",
    "pandas": "Pandas",
    "numpy": "NumPy",
    "pydantic": "Pydantic",
    "pypdf": "PyPDF",
    "python-docx": "python-docx",
    "java": "Java",
    "c++": "C++",
    "c#": "C#",
    "go": "Go",
    "golang": "Go",
    "spark": "Apache Spark",
    "tensorflow": "TensorFlow",
    "pytorch": "PyTorch",
    "scikit-learn": "Scikit-learn",
    "sklearn": "Scikit-learn",
    "power bi": "Power BI",
    "tableau": "Tableau",
}

_EDUCATION_PATTERNS: list[tuple[str, str]] = [
    (r"\bph\.?\s?d\b|\bdoctorate\b", "PhD"),
    (r"\bm\.?\s?tech\b|\bm\.?\s?sc\b|\bm\.?\s?s\.?\b|\bmaster'?s?\b|\bmba\b|\bmca\b", "Master's Degree"),
    (r"\bb\.?\s?tech\b|\bb\.?\s?e\.?\b|\bb\.?\s?sc\b|\bb\.?\s?s\.?\b|\bbachelor'?s?\b|\bbca\b", "Bachelor's Degree"),
    (r"\bdiploma\b", "Diploma"),
    (r"\bcomputer science\b|\bcs\b", "Computer Science"),
    (r"\bdata science\b", "Data Science"),
    (r"\binformation technology\b", "Information Technology"),
    (r"\bsoftware engineering\b", "Software Engineering"),
]

_REQUIRED_HEADERS = re.compile(
    r"^\s*(?:required\s+skills?|must[- ]have|requirements?|qualifications?|technical\s+skills?)\s*:?\s*$",
    re.IGNORECASE,
)
_PREFERRED_HEADERS = re.compile(
    r"^\s*(?:preferred\s+skills?|nice[- ]to[- ]have|bonus|good\s+to\s+have|preferred\s+qualifications?|desired\s+skills?)\s*:?\s*$",
    re.IGNORECASE,
)
_RESPONSIBILITY_HEADERS = re.compile(
    r"^\s*(?:responsibilities|key\s+responsibilities|what\s+you(?:'ll|\s+will)\s+do|duties|role\s+overview)\s*:?\s*$",
    re.IGNORECASE,
)
_EDUCATION_HEADERS = re.compile(
    r"^\s*(?:education|academic\s+requirements?|degree)\s*:?\s*$",
    re.IGNORECASE,
)
_YEARS_PATTERN = re.compile(
    r"(?<!\d)(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:to\s*\d{1,2}\s*)?(?:years?|yrs?)(?:\s+of\s+experience)?",
    re.IGNORECASE,
)
_BULLET_PREFIX = re.compile(r"^\s*(?:[-*•▪◦]|\d+[.)])\s+")
_TITLE_LINE = re.compile(r"^\s*(?:job\s+title|role|position)\s*:\s*(.+)$", re.IGNORECASE)


def canonicalize_skill(skill: str) -> str:
    """Normalize a skill string to its canonical display form."""
    cleaned = re.sub(r"\s+", " ", skill.strip())
    if not cleaned:
        return ""
    lowered = cleaned.lower().rstrip(".,;:")
    return SKILL_ALIASES.get(lowered, cleaned)


def _dedupe_preserve_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        cleaned = re.sub(r"\s+", " ", item.strip())
        if not cleaned:
            continue
        key = cleaned.lower()
        if key not in seen:
            seen.add(key)
            out.append(cleaned)
    return out


def _extract_skills_from_text(text: str) -> list[str]:
    found: list[str] = []
    lowered = text.lower()
    # Sort longest-first so "tailwind css" matches before "tailwind"/"css"
    for alias in sorted(SKILL_ALIASES.keys(), key=len, reverse=True):
        if alias in {"go", "py", "js", "ts", "ml", "cs"}:
            # Guard ultra-short aliases with strict word boundaries
            pattern = rf"(?<![a-zA-Z0-9+#]){re.escape(alias)}(?![a-zA-Z0-9+#])"
            if alias == "go":
                # Avoid matching the English verb "go" by requiring uppercase Go or Go lang context
                if not re.search(r"\bGo(?:lang)?\b", text):
                    continue
        else:
            pattern = rf"(?<![a-zA-Z0-9+#]){re.escape(alias)}(?![a-zA-Z0-9+#])"
        if re.search(pattern, lowered, re.IGNORECASE):
            found.append(SKILL_ALIASES[alias])
    return _dedupe_preserve_order(found)


def _extract_education(text: str) -> list[str]:
    found: list[str] = []
    for pattern, label in _EDUCATION_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            found.append(label)
    return _dedupe_preserve_order(found)


def _infer_experience_level(min_years: float | None, text: str) -> str | None:
    lowered = text.lower()
    if min_years is not None:
        if min_years <= 1:
            return "Entry / Junior (0–1+ yrs)"
        if min_years < 3:
            return "Junior (1–2+ yrs)"
        if min_years < 5:
            return "Mid-Level (3–4+ yrs)"
        return "Senior (5+ yrs)"
    if re.search(r"\bsenior\b|\blead\b|\bprincipal\b|\bstaff\b", lowered):
        return "Senior"
    if re.search(r"\bmid[- ]level\b|\bintermediate\b", lowered):
        return "Mid-Level"
    if re.search(r"\bjunior\b|\bentry[- ]level\b|\bintern\b|\bfresher\b|\bgraduate\b", lowered):
        return "Entry / Junior"
    return None


class JobDescriptionProcessor:
    """Deterministic parser turning raw or structured job descriptions into `JobRequirements`."""

    def process(self, job: JobDescriptionInput | dict) -> JobRequirements:
        if isinstance(job, dict):
            job_input = JobDescriptionInput.model_validate(job)
        else:
            job_input = job

        warnings: list[str] = []
        raw_text = (job_input.description or "").strip()

        if not raw_text and not job_input.required_skills and not job_input.preferred_skills:
            warnings.append("Job description is empty or lacks explicit criteria.")

        title = (job_input.title or "").strip() or None
        if not title and raw_text:
            for line in raw_text.splitlines():
                match = _TITLE_LINE.match(line)
                if match:
                    title = match.group(1).strip()
                    break

        # Section-based extraction from description text
        current_section = "general"
        section_text: dict[str, list[str]] = {
            "general": [],
            "required": [],
            "preferred": [],
            "responsibilities": [],
            "education": [],
        }

        for line in raw_text.splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            if _REQUIRED_HEADERS.match(stripped):
                current_section = "required"
                continue
            if _PREFERRED_HEADERS.match(stripped):
                current_section = "preferred"
                continue
            if _RESPONSIBILITY_HEADERS.match(stripped):
                current_section = "responsibilities"
                continue
            if _EDUCATION_HEADERS.match(stripped):
                current_section = "education"
                continue
            # Also handle inline "Required skills: Python, FastAPI"
            inline_match = re.match(
                r"^(required\s+skills?|must[- ]have|preferred\s+skills?|nice[- ]to[- ]have|responsibilities|education)\s*:\s*(.+)$",
                stripped,
                re.IGNORECASE,
            )
            if inline_match:
                header, rest = inline_match.group(1).lower(), inline_match.group(2).strip()
                if "preferred" in header or "nice" in header:
                    section_text["preferred"].append(rest)
                elif "responsibilit" in header:
                    section_text["responsibilities"].append(rest)
                elif "education" in header:
                    section_text["education"].append(rest)
                else:
                    section_text["required"].append(rest)
                continue
            section_text[current_section].append(stripped)

        # Merge explicit list fields with extracted skills
        required_skills = _dedupe_preserve_order(
            [canonicalize_skill(s) for s in job_input.required_skills]
            + _extract_skills_from_text("\n".join(section_text["required"]))
        )
        preferred_skills = _dedupe_preserve_order(
            [canonicalize_skill(s) for s in job_input.preferred_skills]
            + _extract_skills_from_text("\n".join(section_text["preferred"]))
        )

        # If no required section existed, extract skills from general description
        if not required_skills and section_text["general"]:
            inferred_skills = _extract_skills_from_text("\n".join(section_text["general"]))
            required_skills = [s for s in inferred_skills if s.lower() not in {p.lower() for p in preferred_skills}]

        # Remove duplicates across required and preferred (required takes precedence)
        req_lower = {s.lower() for s in required_skills}
        preferred_skills = [s for s in preferred_skills if s.lower() not in req_lower]

        if not required_skills:
            warnings.append("No required skills identified in job description.")

        # Education requirements
        edu_source = "\n".join(
            job_input.education_requirements + section_text["education"] + section_text["required"]
        )
        education_reqs = _dedupe_preserve_order(
            list(job_input.education_requirements) + _extract_education(edu_source)
        )

        # Experience years & level
        min_years = job_input.min_years_experience
        exp_text = " ".join(filter(None, [job_input.experience_requirements or "", raw_text]))
        if min_years is None and exp_text:
            year_matches = [float(m.group(1)) for m in _YEARS_PATTERN.finditer(exp_text)]
            if year_matches:
                min_years = min(year_matches)
        experience_level = _infer_experience_level(min_years, exp_text)

        if min_years is None and experience_level is None and raw_text:
            warnings.append("Experience requirements were not explicitly specified.")

        # Responsibilities
        responsibilities = _dedupe_preserve_order(
            list(job_input.responsibilities)
            + [_BULLET_PREFIX.sub("", line).strip() for line in section_text["responsibilities"]]
        )

        # Selection criteria summary
        selection_criteria = _dedupe_preserve_order(list(job_input.selection_criteria))
        if not selection_criteria:
            if required_skills:
                selection_criteria.append(f"Required skills: {', '.join(required_skills)}")
            if preferred_skills:
                selection_criteria.append(f"Preferred skills: {', '.join(preferred_skills)}")
            if min_years is not None:
                selection_criteria.append(f"Minimum experience: {min_years:g} year(s)")
            if education_reqs:
                selection_criteria.append(f"Education: {', '.join(education_reqs)}")

        return JobRequirements(
            job_id=job_input.job_id,
            title=title,
            required_skills=required_skills,
            preferred_skills=preferred_skills,
            education_requirements=education_reqs,
            experience_level=experience_level,
            min_years_experience=min_years,
            responsibilities=responsibilities,
            selection_criteria=selection_criteria,
            warnings=warnings,
        )


def process_job_description(job: JobDescriptionInput | dict) -> JobRequirements:
    """Convenience function wrapping `JobDescriptionProcessor().process`."""
    return JobDescriptionProcessor().process(job)
