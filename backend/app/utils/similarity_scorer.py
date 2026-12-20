import logging
import os
import threading
from typing import Dict, List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.config import settings
from app.utils.text_preprocessor import preprocess_for_matching, split_sentences

logger = logging.getLogger(__name__)

# Base scoring formula:
# S = 0.25*T + 0.20*K + 0.20*M + 0.25*R + 0.10*E
BASE_WEIGHTS: Dict[str, float] = {
    "tfidf": 0.25,
    "keyword": 0.20,
    "semantic": 0.20,
    "skill": 0.25,
    "experience": 0.10,
}

_st_model = None
_st_model_name: Optional[str] = None
_st_attempted = False
_st_error: Optional[str] = None
_st_lock = threading.Lock()


def _detect_local_hf_cached_models() -> List[str]:
    """Check local HuggingFace cache for pre-downloaded sentence-transformer models."""
    found: List[str] = []
    hub_dir = os.path.join(os.path.expanduser("~"), ".cache", "huggingface", "hub")
    if not os.path.isdir(hub_dir):
        return found
    for entry in os.listdir(hub_dir):
        if entry.startswith("models--sentence-transformers--"):
            slug = entry.replace("models--sentence-transformers--", "sentence-transformers/")
            found.append(slug)
    return found


def get_semantic_model():
    """
    Lazily load SentenceTransformer once and cache in memory.
    Tries configured model first; if offline/unavailable, tries locally cached
    sentence-transformers models (always reporting exact model name loaded).
    """
    global _st_model, _st_model_name, _st_attempted, _st_error
    if _st_attempted:
        return _st_model, _st_model_name
    if not settings.ENABLE_SEMANTIC_MODEL:
        _st_attempted = True
        _st_error = "Semantic model disabled via ENABLE_SEMANTIC_MODEL=false."
        return None, None

    with _st_lock:
        if _st_attempted:
            return _st_model, _st_model_name
        _st_attempted = True
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore
        except Exception as exc:
            _st_error = f"sentence-transformers package unavailable: {exc}"
            logger.warning(_st_error)
            return None, None

        candidates: List[Tuple[str, bool]] = []
        # 1. Preferred configured model from local cache first (fast & works offline)
        candidates.append((settings.SENTENCE_TRANSFORMER_MODEL, True))
        # 2. Any other pre-cached sentence-transformers model in HF hub
        for cached in _detect_local_hf_cached_models():
            if cached != settings.SENTENCE_TRANSFORMER_MODEL:
                candidates.append((cached, True))
        # 3. Allow download of configured model if network is available
        candidates.append((settings.SENTENCE_TRANSFORMER_MODEL, False))

        last_exc = None
        for model_name, local_only in candidates:
            try:
                model = SentenceTransformer(model_name, local_files_only=local_only)
                _st_model = model
                _st_model_name = model_name
                _st_error = None
                logger.info("Loaded SentenceTransformer model: %s (local_only=%s)", model_name, local_only)
                return _st_model, _st_model_name
            except Exception as exc:
                last_exc = exc
                continue

        _st_error = f"Could not load SentenceTransformer model: {last_exc}"
        logger.warning(_st_error)
        return None, None


def get_semantic_status() -> Dict:
    model, name = get_semantic_model()
    return {
        "available": model is not None,
        "model_name": name,
        "error": _st_error,
    }


def compute_tfidf_similarity(resume_text: str, job_text: str) -> float:
    """
    Compute TF-IDF cosine similarity using English stop words, unigrams + bigrams, max 5000 features.
    Returns normalized float in [0, 1].
    """
    clean_r = preprocess_for_matching(resume_text)
    clean_j = preprocess_for_matching(job_text)
    if not clean_r.strip() or not clean_j.strip():
        return 0.0

    try:
        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            max_features=5000,
            token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9+#.\-]{1,}\b",
        )
        tfidf_matrix = vectorizer.fit_transform([clean_r, clean_j])
        sim = float(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0])
        return round(min(max(sim, 0.0), 1.0), 4)
    except ValueError:
        return 0.0


def compute_semantic_similarity(resume_text: str, job_text: str) -> Dict:
    """
    Compute real sentence-embedding cosine similarity between resume and job description.
    Never fabricates a score if the model cannot be loaded.
    """
    model, model_name = get_semantic_model()
    if model is None:
        return {
            "available": False,
            "score": None,
            "model_name": None,
            "note": _st_error or "SentenceTransformer model unavailable.",
        }

    r_sents = split_sentences(resume_text, max_sentences=60)
    j_sents = split_sentences(job_text, max_sentences=40)
    if not r_sents or not j_sents:
        return {
            "available": True,
            "score": 0.0,
            "model_name": model_name,
            "note": "Insufficient text sentences to compute semantic similarity.",
        }

    try:
        r_emb = model.encode(r_sents, normalize_embeddings=True, show_progress_bar=False)
        j_emb = model.encode(j_sents, normalize_embeddings=True, show_progress_bar=False)

        # Cross-sentence similarity matrix (JD sentences x Resume sentences)
        sim_matrix = np.matmul(j_emb, r_emb.T)
        # For each JD sentence, find best matching resume sentence (coverage-oriented)
        best_per_jd = np.max(sim_matrix, axis=1)
        # Also document-level mean-pooled similarity for global context
        r_mean = np.mean(r_emb, axis=0)
        j_mean = np.mean(j_emb, axis=0)
        r_norm = r_mean / (np.linalg.norm(r_mean) + 1e-12)
        j_norm = j_mean / (np.linalg.norm(j_mean) + 1e-12)
        doc_sim = float(np.dot(r_norm, j_norm))

        combined = 0.65 * float(np.mean(best_per_jd)) + 0.35 * doc_sim
        score = round(min(max(combined, 0.0), 1.0), 4)
        return {
            "available": True,
            "score": score,
            "model_name": model_name,
            "note": f"Computed using {model_name} across {len(r_sents)} resume and {len(j_sents)} JD sentences.",
        }
    except Exception as exc:
        logger.warning("Semantic similarity inference failed: %s", exc)
        return {
            "available": False,
            "score": None,
            "model_name": model_name,
            "note": f"Semantic inference failed: {exc}",
        }


def compute_weighted_overall_score(
    tfidf_score: Optional[float],
    keyword_score: Optional[float],
    semantic_score: Optional[float],
    skill_score: Optional[float],
    experience_score: Optional[float],
) -> Dict:
    """
    Calculate overall compatibility score (0-100) using:
        S = 0.25*T + 0.20*K + 0.20*M + 0.25*R + 0.10*E

    If any component is unavailable (None), it is excluded and weights of the
    available components are proportionally renormalized to sum to 1.0.
    The exact effective weights and unavailable components are returned transparently.
    """
    components = {
        "tfidf": tfidf_score,
        "keyword": keyword_score,
        "semantic": semantic_score,
        "skill": skill_score,
        "experience": experience_score,
    }
    available = {k: v for k, v in components.items() if v is not None}
    unavailable = [k for k, v in components.items() if v is None]

    if not available:
        return {
            "overall_score": 0.0,
            "weights_used": {},
            "unavailable_components": unavailable,
            "scoring_note": "No scoring components were available.",
        }

    total_base = sum(BASE_WEIGHTS[k] for k in available)
    weights_used = {k: round(BASE_WEIGHTS[k] / total_base, 4) for k in available}
    weighted_sum = sum((BASE_WEIGHTS[k] / total_base) * available[k] for k in available)
    overall_pct = round(min(max(weighted_sum * 100.0, 0.0), 100.0), 2)

    if unavailable:
        note = (
            f"Base formula: 0.25*TF-IDF + 0.20*Keyword + 0.20*Semantic + 0.25*Skill + 0.10*Experience. "
            f"Unavailable components ({', '.join(unavailable)}) were excluded and remaining weights "
            "were proportionally renormalized to sum to 100%. "
            "This is an application-defined compatibility estimate, not a vendor ATS score."
        )
    else:
        note = (
            "Calculated with full formula: 0.25*TF-IDF + 0.20*Keyword + 0.20*Semantic + 0.25*Skill + 0.10*Experience. "
            "This is an application-defined compatibility estimate, not a vendor ATS score or hiring guarantee."
        )

    return {
        "overall_score": overall_pct,
        "weights_used": weights_used,
        "unavailable_components": unavailable,
        "scoring_note": note,
    }


def categorize_score(score_pct: float) -> str:
    if score_pct >= 80:
        return "Strong Match"
    if score_pct >= 60:
        return "Moderate Match"
    if score_pct >= 40:
        return "Partial Match"
    return "Low Match"
