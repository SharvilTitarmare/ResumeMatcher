import io
import re
from pathlib import Path
from typing import Dict, List, Tuple

from app.utils.skill_extractor import extract_skills
from app.utils.text_preprocessor import clean_text

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
    "application/octet-stream",  # some browsers send this for docx/txt
}

SECTION_HEADERS = {
    "summary": r"^(?:professional\s+summary|summary|profile|objective|career\s+objective|about\s+me)$",
    "skills": r"^(?:skills|technical\s+skills|core\s+competencies|technologies|tech\s+stack|key\s+skills|tools\s+&\s+technologies)$",
    "experience": r"^(?:experience|work\s+experience|professional\s+experience|employment|employment\s+history|career\s+history|internships?)$",
    "education": r"^(?:education|academic\s+background|academics|qualifications|educational\s+qualifications)$",
    "projects": r"^(?:projects|academic\s+projects|personal\s+projects|key\s+projects|selected\s+projects)$",
    "certifications": r"^(?:certifications?|licenses?\s*(?:&|and)?\s*certifications?|courses?\s*(?:&|and)?\s*certifications?|awards?\s*(?:&|and)?\s*certifications?)$",
}


def validate_upload_file(filename: str, content_type: str, data: bytes, max_bytes: int) -> str:
    """Validate file extension, size, MIME type, and basic magic bytes. Returns normalized extension."""
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file type '{ext or 'unknown'}'. Allowed: PDF, DOCX, TXT.")
    if not data:
        raise ValueError("Uploaded file is empty.")
    if len(data) > max_bytes:
        raise ValueError(f"File exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB.")
    if content_type and content_type.lower() not in ALLOWED_MIME_TYPES:
        raise ValueError(f"Invalid MIME type '{content_type}'. Allowed: PDF, DOCX, TXT.")

    # Basic magic-byte check to guard against renamed executables/images
    if ext == ".pdf" and not data.lstrip().startswith(b"%PDF"):
        raise ValueError("File does not appear to be a valid PDF document.")
    if ext == ".docx" and not data.startswith(b"PK"):
        raise ValueError("File does not appear to be a valid DOCX archive.")
    if ext == ".txt":
        # Reject binary null bytes
        if b"\x00" in data[:4096]:
            raise ValueError("TXT file appears to contain binary data.")
    return ext


def extract_text_from_bytes(data: bytes, ext: str) -> str:
    """Extract raw text from PDF, DOCX, or TXT bytes."""
    ext = ext.lower()
    if ext == ".pdf":
        text_parts: List[str] = []
        # Primary: pdfplumber
        try:
            import pdfplumber

            with pdfplumber.open(io.BytesIO(data)) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text() or ""
                    if page_text.strip():
                        text_parts.append(page_text)
        except Exception:
            text_parts = []

        # Fallback: PyPDF2
        if not text_parts:
            try:
                from PyPDF2 import PdfReader

                reader = PdfReader(io.BytesIO(data))
                for page in reader.pages:
                    page_text = page.extract_text() or ""
                    if page_text.strip():
                        text_parts.append(page_text)
            except Exception as exc:
                raise ValueError(f"Unable to parse PDF file: {exc}") from exc

        return clean_text("\n".join(text_parts))

    if ext == ".docx":
        try:
            from docx import Document

            doc = Document(io.BytesIO(data))
            lines: List[str] = []
            for p in doc.paragraphs:
                if p.text.strip():
                    lines.append(p.text)
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_text:
                        lines.append(row_text)
            return clean_text("\n".join(lines))
        except Exception as exc:
            raise ValueError(f"Unable to parse DOCX file: {exc}") from exc

    if ext == ".txt":
        for encoding in ("utf-8", "utf-8-sig", "latin-1"):
            try:
                return clean_text(data.decode(encoding))
            except UnicodeDecodeError:
                continue
        raise ValueError("Unable to decode TXT file as UTF-8 or Latin-1.")

    raise ValueError(f"Unsupported extension: {ext}")


def detect_sections(text: str) -> Dict[str, List[str]]:
    """Split cleaned resume text into named sections based on standard headings."""
    sections: Dict[str, List[str]] = {"header": []}
    current = "header"

    for line in text.split("\n"):
        stripped = line.strip()
        if not stripped:
            continue
        candidate = re.sub(r"[:\-_|]+$", "", stripped).strip().lower()
        matched_section = None
        if len(candidate) <= 45:
            for sec_name, pattern in SECTION_HEADERS.items():
                if re.match(pattern, candidate, re.IGNORECASE):
                    matched_section = sec_name
                    break
        if matched_section:
            current = matched_section
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(stripped)
    return sections


def extract_personal_info(text: str, header_lines: List[str]) -> Dict[str, str]:
    """Extract only information actually present in the resume. Never fabricates missing fields."""
    email_match = re.search(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", text)
    phone_match = re.search(
        r"(?:\+?\d{1,3}[\s\-\.]?)?(?:\(?\d{3}\)?[\s\-\.]?)\d{3}[\s\-\.]?\d{4}",
        text,
    )
    linkedin_match = re.search(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9_\-/]+", text, re.IGNORECASE)
    github_match = re.search(r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9_\-]+", text, re.IGNORECASE)

    # Best-effort candidate name from first clean header line (no email/phone/url)
    name = ""
    for line in header_lines[:4]:
        if re.search(r"[@]|http|linkedin|github|\d{5}", line, re.IGNORECASE):
            continue
        words = line.split()
        if 1 <= len(words) <= 4 and all(re.match(r"^[A-Za-z][A-Za-z\.\-']*$", w) for w in words):
            name = line.strip()
            break

    return {
        "name": name,
        "email": email_match.group(0) if email_match else "",
        "phone": phone_match.group(0).strip() if phone_match else "",
        "linkedin": linkedin_match.group(0) if linkedin_match else "",
        "github": github_match.group(0) if github_match else "",
    }


def _parse_simple_entries(lines: List[str], max_items: int = 15) -> List[str]:
    entries: List[str] = []
    for line in lines:
        cleaned = re.sub(r"^[\-\*•\s]+", "", line).strip()
        if len(cleaned) >= 4:
            entries.append(cleaned)
        if len(entries) >= max_items:
            break
    return entries


def extract_education_entries(sections: Dict[str, List[str]], full_text: str) -> List[Dict]:
    edu_lines = sections.get("education", [])
    if not edu_lines:
        # Fallback: scan lines mentioning degrees
        degree_pat = re.compile(
            r"\b(b\.?tech|b\.?e\.?|b\.?s\.?|b\.?sc|bachelor|m\.?tech|m\.?s\.?|m\.?sc|master|mba|ph\.?d|doctorate|diploma)\b",
            re.IGNORECASE,
        )
        edu_lines = [l for l in full_text.split("\n") if degree_pat.search(l)]

    entries: List[Dict] = []
    year_pat = re.compile(r"\b(19|20)\d{2}\b")
    for line in edu_lines[:10]:
        years = year_pat.findall(line)
        # Re-extract full 4-digit years
        full_years = re.findall(r"\b(?:19|20)\d{2}\b", line)
        entries.append({
            "raw": line,
            "graduation_year": int(full_years[-1]) if full_years else None,
        })
    return entries


def extract_experience_entries(sections: Dict[str, List[str]]) -> List[Dict]:
    exp_lines = sections.get("experience", [])
    entries: List[Dict] = []
    date_pat = re.compile(
        r"\b(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+)?(?:19|20)\d{2}\s*(?:-|–|—|to)\s*(?:present|current|now|(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+)?(?:19|20)\d{2})\b",
        re.IGNORECASE,
    )
    intern_pat = re.compile(r"\b(intern|internship|trainee|apprentice)\b", re.IGNORECASE)

    current_entry = None
    for line in exp_lines:
        date_match = date_pat.search(line)
        is_bullet = line.startswith(("-", "*", "•"))
        if date_match and not is_bullet:
            if current_entry:
                entries.append(current_entry)
            current_entry = {
                "title_line": line,
                "date_range": date_match.group(0),
                "is_internship": bool(intern_pat.search(line)),
                "highlights": [],
            }
        elif current_entry and len(current_entry["highlights"]) < 6:
            current_entry["highlights"].append(re.sub(r"^[\-\*•\s]+", "", line).strip())
        elif not current_entry and not is_bullet and len(line) > 5:
            current_entry = {
                "title_line": line,
                "date_range": "",
                "is_internship": bool(intern_pat.search(line)),
                "highlights": [],
            }
    if current_entry:
        entries.append(current_entry)
    return entries[:15]


def parse_resume_bytes(data: bytes, filename: str, content_type: str, max_bytes: int) -> Tuple[str, Dict]:
    """Validate, extract, and structure a resume file. Returns (extension, structured_dict)."""
    ext = validate_upload_file(filename, content_type, data, max_bytes)
    raw_text = extract_text_from_bytes(data, ext)
    if not raw_text or len(raw_text.strip()) < 10:
        raise ValueError("No readable text could be extracted from the uploaded file.")
    return ext, parse_resume_text(raw_text)


def parse_resume_text(raw_text: str) -> Dict:
    """Parse already-extracted resume text into structured sections and skills."""
    cleaned = clean_text(raw_text)
    sections = detect_sections(cleaned)
    personal_info = extract_personal_info(cleaned, sections.get("header", []))
    skills = extract_skills(cleaned)
    education = extract_education_entries(sections, cleaned)
    experience = extract_experience_entries(sections)
    projects = _parse_simple_entries(sections.get("projects", []), max_items=12)
    certifications = _parse_simple_entries(sections.get("certifications", []), max_items=12)

    return {
        "personal_information": personal_info,
        "education": education,
        "experience": experience,
        "projects": projects,
        "skills": skills,
        "certifications": certifications,
        "sections_detected": sorted([k for k in sections.keys() if k != "header" and sections[k]]),
        "raw_text": cleaned,
    }
