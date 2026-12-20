import logging
import re
import threading
from typing import List, Optional

from app.core.config import settings

logger = logging.getLogger(__name__)

# Minimal curated English stop words (used when spaCy model is unavailable)
STOP_WORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and",
    "any", "are", "as", "at", "be", "because", "been", "before", "being", "below",
    "between", "both", "but", "by", "can", "could", "did", "do", "does", "doing",
    "down", "during", "each", "few", "for", "from", "further", "had", "has", "have",
    "having", "he", "her", "here", "hers", "herself", "him", "himself", "his", "how",
    "i", "if", "in", "into", "is", "it", "its", "itself", "just", "me", "more",
    "most", "my", "myself", "no", "nor", "not", "now", "of", "off", "on", "once",
    "only", "or", "other", "our", "ours", "ourselves", "out", "over", "own", "same",
    "she", "should", "so", "some", "such", "than", "that", "the", "their", "theirs",
    "them", "themselves", "then", "there", "these", "they", "this", "those", "through",
    "to", "too", "under", "until", "up", "very", "was", "we", "were", "what", "when",
    "where", "which", "while", "who", "whom", "why", "will", "with", "would", "you",
    "your", "yours", "yourself", "yourselves", "also", "etc", "via", "using", "used",
    "work", "working", "role", "position", "candidate", "team", "company", "must",
    "ability", "strong", "good", "excellent", "experience", "experienced", "required",
    "preferred", "plus", "including", "within", "across", "responsibilities", "requirements",
    "qualifications", "job", "description", "skills", "knowledge", "years", "year",
}

_spacy_nlp = None
_spacy_attempted = False
_spacy_lock = threading.Lock()


def get_spacy_nlp():
    """Lazily load configured spaCy model if installed. Never crashes if missing."""
    global _spacy_nlp, _spacy_attempted
    if _spacy_attempted:
        return _spacy_nlp
    with _spacy_lock:
        if _spacy_attempted:
            return _spacy_nlp
        _spacy_attempted = True
        try:
            import spacy  # type: ignore

            _spacy_nlp = spacy.load(settings.SPACY_MODEL)
            logger.info("Loaded spaCy model: %s", settings.SPACY_MODEL)
        except Exception as exc:
            logger.info("spaCy model '%s' unavailable (%s); using regex NLP fallback.", settings.SPACY_MODEL, exc)
            _spacy_nlp = None
        return _spacy_nlp


def is_spacy_available() -> bool:
    return get_spacy_nlp() is not None


def clean_text(text: str) -> str:
    """Normalize whitespace and strip non-printable control characters while keeping structure."""
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    # Remove null and control characters except newline and tab
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", text)
    # Normalize bullet symbols
    text = re.sub(r"[•▪◦‣●■◆►▸]", "- ", text)
    # Collapse horizontal whitespace per line
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    # Collapse 3+ consecutive blank lines
    cleaned = "\n".join(lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def preprocess_for_matching(text: str) -> str:
    """Lowercase, strip noisy punctuation (preserving tech tokens like c++, c#, .net, node.js)."""
    if not text:
        return ""
    text = text.lower()
    # Keep alphanumeric, spaces, plus, hash, dot, hyphen, slash
    text = re.sub(r"[^a-z0-9+#.\-/\s]", " ", text)
    tokens = []
    nlp = get_spacy_nlp()
    if nlp is not None:
        doc = nlp(text[:100000])
        for tok in doc:
            lemma = tok.lemma_.strip().lower()
            if not lemma or tok.is_space or tok.is_punct:
                continue
            if lemma in STOP_WORDS and len(lemma) > 1:
                continue
            if len(lemma) < 2 and lemma not in {"c", "r"}:
                continue
            tokens.append(lemma)
        return " ".join(tokens)

    for raw in text.split():
        tok = raw.strip(".-/")
        if not tok:
            continue
        if tok in STOP_WORDS:
            continue
        if len(tok) < 2 and tok not in {"c", "r"}:
            continue
        tokens.append(tok)
    return " ".join(tokens)


def split_sentences(text: str, max_sentences: int = 80) -> List[str]:
    """Split text into meaningful sentences/bullet chunks for semantic embedding."""
    if not text:
        return []
    cleaned = clean_text(text)
    raw_chunks = re.split(r"(?:\n+|(?<=[.!?])\s+)", cleaned)
    sentences: List[str] = []
    for chunk in raw_chunks:
        c = re.sub(r"^[-\*\d\.\)\s]+", "", chunk).strip()
        if len(c) >= 18:
            sentences.append(c)
        if len(sentences) >= max_sentences:
            break
    if not sentences and cleaned:
        sentences.append(cleaned[:500])
    return sentences


def tokenize_words(text: str) -> List[str]:
    if not text:
        return []
    return re.findall(r"[A-Za-z][A-Za-z0-9+#.\-]*", text.lower())
