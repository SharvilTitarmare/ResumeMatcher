"""
SkillMatch AI ML & ESCO Runtime Pipeline.

Loads artifacts saved under `SkillMatch/models/`:
  - resume_classifier.pkl      (trained scikit-learn pipeline)
  - model_metadata.json        (exact metrics & scope metadata)
  - esco_knowledge_base.json   (2,942 occupations + 13,485 skills)
  - esco_skill_index.pkl       (fast inverted first-word skill/synonym index)
  - esco_category_mapping.json (24 Resume.csv categories -> ESCO/ISCO clusters)

Provides honest, grounded resume classification, ESCO skill extraction,
and ESCO essential/optional skill-based occupation recommendations & gap analysis.
"""

import html
import json
import logging
import math
import pickle
import re
import threading
import unicodedata
from pathlib import Path
from typing import Dict, List, Optional

import joblib
import numpy as np

logger = logging.getLogger(__name__)

# SkillMatch/backend/app/utils/ml_pipeline.py -> parents[3] == SkillMatch/
PROJECT_ROOT = Path(__file__).resolve().parents[3]
MODELS_DIR = PROJECT_ROOT / "models"
REPORTS_DIR = PROJECT_ROOT / "training" / "reports"

_lock = threading.Lock()
_classifier = None
_classifier_attempted = False
_metadata: Optional[Dict] = None

_esco_kb: Optional[Dict] = None
_esco_occ_by_id: Dict[str, Dict] = {}
_esco_skill_index: Optional[Dict] = None
_esco_cat_mapping: Dict[str, Dict] = {}
_esco_attempted = False


def _clean_for_inference(raw: str) -> str:
    if not raw:
        return ""
    text = html.unescape(raw)
    text = re.sub(r"<[^>]+>", " ", text)
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\ufffd", " ")
    text = re.sub(r"[\u2010-\u2015\u2212]", "-", text)
    text = text.replace("\u2018", "'").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    text = re.sub(r"[•▪◦‣●■◆►▸➢➤❖★☆·]+", " ", text)
    for pat in (r"\bcompany\s+name\b", r"\bcity\s*,?\s*state\b", r"\bstate\s*,\s*usa\b", r"\bcurrent\s+company\b"):
        text = re.sub(pat, " ", text, flags=re.IGNORECASE)
    text = re.sub(r"[^A-Za-z0-9\s+#.\-/&,:;()'\"%]", " ", text)
    text = re.sub(r"\s+([,.;:])(?=\s|$)", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def _display_category(cat: str) -> str:
    return " ".join(p if p in {"HR", "BPO"} else p.title() for p in str(cat).split("-"))


def _ensure_classifier_loaded():
    global _classifier, _classifier_attempted, _metadata
    if _classifier_attempted:
        return _classifier, _metadata
    with _lock:
        if _classifier_attempted:
            return _classifier, _metadata
        _classifier_attempted = True
        model_path = MODELS_DIR / "resume_classifier.pkl"
        meta_path = MODELS_DIR / "model_metadata.json"
        if meta_path.exists():
            try:
                _metadata = json.loads(meta_path.read_text(encoding="utf-8"))
            except Exception as exc:
                logger.warning("Failed to load model_metadata.json: %s", exc)
        if model_path.exists():
            try:
                _classifier = joblib.load(model_path)
                logger.info("Loaded trained resume classifier from %s", model_path)
            except Exception as exc:
                logger.warning("Failed to load resume_classifier.pkl: %s", exc)
                _classifier = None
        else:
            logger.info("Trained classifier not found at %s", model_path)
        return _classifier, _metadata


def _ensure_esco_loaded():
    global _esco_kb, _esco_occ_by_id, _esco_skill_index, _esco_cat_mapping, _esco_attempted
    if _esco_attempted:
        return _esco_kb, _esco_skill_index, _esco_cat_mapping
    with _lock:
        if _esco_attempted:
            return _esco_kb, _esco_skill_index, _esco_cat_mapping
        _esco_attempted = True
        kb_path = MODELS_DIR / "esco_knowledge_base.json"
        idx_path = MODELS_DIR / "esco_skill_index.pkl"
        map_path = MODELS_DIR / "esco_category_mapping.json"

        if kb_path.exists():
            try:
                _esco_kb = json.loads(kb_path.read_text(encoding="utf-8"))
                _esco_occ_by_id = {o["id"]: o for o in _esco_kb.get("occupations", [])}
                logger.info("Loaded ESCO KB: %d occupations, %d skills", len(_esco_occ_by_id), _esco_kb.get("skill_count", 0))
            except Exception as exc:
                logger.warning("Failed to load ESCO KB: %s", exc)

        if idx_path.exists():
            try:
                with open(idx_path, "rb") as f:
                    _esco_skill_index = pickle.load(f)
                logger.info("Loaded ESCO skill index (%d unique terms)", _esco_skill_index.get("total_unique_terms", 0))
            except Exception as exc:
                logger.warning("Failed to load ESCO skill index: %s", exc)

        if map_path.exists():
            try:
                _esco_cat_mapping = json.loads(map_path.read_text(encoding="utf-8"))
            except Exception as exc:
                logger.warning("Failed to load ESCO category mapping: %s", exc)

        return _esco_kb, _esco_skill_index, _esco_cat_mapping


def get_pipeline_status() -> Dict:
    clf, meta = _ensure_classifier_loaded()
    kb, idx, cat_map = _ensure_esco_loaded()
    return {
        "classifier_available": clf is not None,
        "classifier_algorithm": (meta or {}).get("primary_model", {}).get("algorithm") if meta else None,
        "classifier_metrics": (meta or {}).get("primary_model", {}).get("metrics") if meta else None,
        "masked_benchmark_metrics": (meta or {}).get("masked_model", {}).get("metrics") if meta else None,
        "categories_count": len((meta or {}).get("dataset", {}).get("categories", [])) if meta else 0,
        "scope_note": (meta or {}).get("scope_note"),
        "esco_available": kb is not None and idx is not None,
        "esco_occupations": len(_esco_occ_by_id),
        "esco_skills": (kb or {}).get("skill_count", 0) if kb else 0,
        "esco_indexed_terms": (idx or {}).get("total_unique_terms", 0) if idx else 0,
        "esco_categories_mapped": len(cat_map or {}),
    }


def get_full_evaluation_report() -> Optional[Dict]:
    eval_path = REPORTS_DIR / "phase6_evaluation_results.json"
    if eval_path.exists():
        return json.loads(eval_path.read_text(encoding="utf-8"))
    _, meta = _ensure_classifier_loaded()
    return meta


def classify_resume(text: str, top_k: int = 5) -> Dict:
    clf, meta = _ensure_classifier_loaded()
    if clf is None:
        return {
            "available": False,
            "error": "Trained resume classifier artifact (models/resume_classifier.pkl) is not loaded.",
        }

    cleaned = _clean_for_inference(text)
    if len(cleaned.split()) < 5:
        return {
            "available": False,
            "error": "Resume text is too short for reliable category classification (minimum 5 words).",
        }

    probs = clf.predict_proba([cleaned])[0]
    classes = list(clf.classes_)
    top_indices = np.argsort(probs)[::-1][:top_k]

    top_predictions = [
        {
            "category": str(classes[i]),
            "category_display": _display_category(classes[i]),
            "probability": round(float(probs[i]), 4),
            "confidence_pct": round(float(probs[i]) * 100, 1),
        }
        for i in top_indices
    ]

    best = top_predictions[0]
    low_confidence = best["probability"] < 0.25
    return {
        "available": True,
        "predicted_category": best["category"],
        "category_display": best["category_display"],
        "confidence": best["probability"],
        "confidence_pct": best["confidence_pct"],
        "low_confidence": low_confidence,
        "low_confidence_note": (
            "Low prediction confidence (<25%). This resume likely uses modern/niche terminology "
            "under-represented in the Kaggle Resume.csv training corpus."
            if low_confidence
            else None
        ),
        "top_predictions": top_predictions,
        "model_algorithm": (meta or {}).get("primary_model", {}).get("algorithm"),
        "model_metrics": (meta or {}).get("primary_model", {}).get("metrics"),
        "masked_metrics": (meta or {}).get("masked_model", {}).get("metrics"),
        "scope_note": (
            "Predicts one of 24 broad job categories from resume text. "
            "This is resume category classification — NOT supervised candidate-job matching."
        ),
    }


def extract_esco_skills(text: str, max_skills: int = 60) -> List[Dict]:
    """
    Fast inverted-index lookup of canonical ESCO skills & altLabel synonyms in text.
    Uses word-boundary verification to prevent substring false positives.
    """
    _, idx, _ = _ensure_esco_loaded()
    if not idx or not text:
        return []

    skills_by_id = idx["skills_by_id"]
    first_word_index = idx["first_word_index"]

    norm_text = re.sub(r"\s+", " ", text.lower())
    # Unique word tokens present in text
    tokens = set(re.findall(r"[a-z0-9][a-z0-9+#.\-]*", norm_text))

    matched: Dict[str, Dict] = {}
    for fw in tokens:
        candidates = first_word_index.get(fw)
        if not candidates:
            continue
        for phrase, sid in candidates:
            if sid in matched:
                continue
            if phrase not in norm_text:
                continue
            # Confirm word boundaries for exact match
            if not re.search(rf"(?<![a-z0-9_+#]){re.escape(phrase)}(?![a-z0-9_+#])", norm_text):
                continue
            info = skills_by_id.get(sid)
            if not info:
                continue
            matched[sid] = {
                "id": sid,
                "uri": info["uri"],
                "label": info["label"],
                "skill_type": info["skill_type"],
                "reuse_level": info["reuse_level"],
                "matched_term": phrase,
                "occupation_count": info.get("occupation_count", 0),
                "related_skills": info.get("related_skills", [])[:4],
            }

    # Sort by specificity (rarer domain skills first, then skill/competence, then phrase length)
    results = sorted(
        matched.values(),
        key=lambda s: (
            s["reuse_level"] == "transversal",
            s["occupation_count"] if s["occupation_count"] > 0 else 9999,
            -len(s["matched_term"]),
        ),
    )
    return results[:max_skills]


def recommend_esco_occupations(
    extracted_esco_skills: List[Dict],
    predicted_category: Optional[str] = None,
    top_k: int = 8,
) -> List[Dict]:
    """
    Recommend ESCO occupations based on REAL weighted overlap of extracted ESCO skills
    against each occupation's essential & optional skill lists (zero fabricated scores).
    """
    kb, idx, cat_map = _ensure_esco_loaded()
    if not kb or not idx or not extracted_esco_skills:
        return []

    skills_by_id = idx["skills_by_id"]
    cand_ids = {s["id"] for s in extracted_esco_skills}
    total_occs = max(len(_esco_occ_by_id), 1)

    def skill_idf(sid: str) -> float:
        occ_cnt = skills_by_id.get(sid, {}).get("occupation_count", 1)
        return math.log((total_occs + 1) / (occ_cnt + 1)) + 1.0

    cat_prefixes = []
    if predicted_category and predicted_category in (cat_map or {}):
        cat_prefixes = cat_map[predicted_category].get("isco_prefixes", [])

    scored = []
    for occ in kb.get("occupations", []):
        ess = occ["essential_skill_ids"]
        opt = occ["optional_skill_ids"]
        if not ess and not opt:
            continue

        matched_ess = [sid for sid in ess if sid in cand_ids]
        matched_opt = [sid for sid in opt if sid in cand_ids]
        if not matched_ess and len(matched_opt) < 2:
            continue

        # Real IDF-weighted essential coverage (75%) + optional coverage (25%)
        ess_total_w = sum(skill_idf(s) for s in ess) or 1.0
        ess_match_w = sum(skill_idf(s) for s in matched_ess)
        ess_cov = ess_match_w / ess_total_w

        opt_total_w = sum(skill_idf(s) for s in opt) or 1.0
        opt_match_w = sum(skill_idf(s) for s in matched_opt)
        opt_cov = opt_match_w / opt_total_w

        raw_score = 0.75 * ess_cov + 0.25 * opt_cov
        in_cluster = any(occ["isco_group"].startswith(p) for p in cat_prefixes) if cat_prefixes else False

        missing_ess = [
            {
                "id": sid,
                "label": skills_by_id[sid]["label"],
                "skill_type": skills_by_id[sid]["skill_type"],
            }
            for sid in ess
            if sid not in cand_ids and sid in skills_by_id
        ]

        scored.append({
            "id": occ["id"],
            "uri": occ["uri"],
            "label": occ["label"],
            "isco_group": occ["isco_group"],
            "isco_group_name": occ["isco_group_name"],
            "isco_major_name": occ["isco_major_name"],
            "description": occ["description"][:380],
            "alignment_score": round(raw_score * 100, 1),
            "essential_coverage_pct": round((len(matched_ess) / max(len(ess), 1)) * 100, 1),
            "optional_coverage_pct": round((len(matched_opt) / max(len(opt), 1)) * 100, 1),
            "matched_essential_count": len(matched_ess),
            "total_essential_count": len(ess),
            "matched_optional_count": len(matched_opt),
            "total_optional_count": len(opt),
            "in_predicted_category_cluster": in_cluster,
            "matched_essential_skills": [
                {"id": sid, "label": skills_by_id[sid]["label"]}
                for sid in matched_ess[:10]
                if sid in skills_by_id
            ],
            "matched_optional_skills": [
                {"id": sid, "label": skills_by_id[sid]["label"]}
                for sid in matched_opt[:8]
                if sid in skills_by_id
            ],
            "missing_essential_skills": missing_ess[:10],
        })

    # Rank primarily by real skill-alignment score, gently breaking ties by predicted category cluster
    scored.sort(key=lambda r: (-(r["alignment_score"] + (3.0 if r["in_predicted_category_cluster"] else 0.0)), -r["matched_essential_count"]))
    return scored[:top_k]


def search_esco_skills(query: str, skill_type: Optional[str] = None, limit: int = 25) -> List[Dict]:
    _, idx, _ = _ensure_esco_loaded()
    if not idx:
        return []
    q = (query or "").strip().lower()
    results = []
    for info in idx["skills_by_id"].values():
        if skill_type and info["skill_type"] != skill_type:
            continue
        if q:
            in_lbl = q in info["label"].lower()
            in_alt = any(q in a.lower() for a in info.get("alt_labels", []))
            if not (in_lbl or in_alt):
                continue
            rank = 0 if info["label"].lower() == q else (1 if info["label"].lower().startswith(q) else 2)
        else:
            rank = 2
        results.append((rank, -info.get("occupation_count", 0), {
            "id": info["id"],
            "uri": info["uri"],
            "label": info["label"],
            "skill_type": info["skill_type"],
            "reuse_level": info["reuse_level"],
            "description": info["description"],
            "alt_labels": info["alt_labels"][:8],
            "occupation_count": info.get("occupation_count", 0),
            "related_skills": info.get("related_skills", [])[:6],
        }))
    results.sort(key=lambda x: (x[0], x[1]))
    return [r[2] for r in results[:limit]]


def search_esco_occupations(query: str, isco_prefix: Optional[str] = None, limit: int = 25) -> List[Dict]:
    kb, _, _ = _ensure_esco_loaded()
    if not kb:
        return []
    q = (query or "").strip().lower()
    results = []
    for occ in kb.get("occupations", []):
        if isco_prefix and not occ["isco_group"].startswith(isco_prefix.strip()):
            continue
        if q:
            in_lbl = q in occ["label"].lower()
            in_alt = any(q in a.lower() for a in occ.get("alt_labels", []))
            in_desc = q in occ.get("description", "").lower()
            if not (in_lbl or in_alt or in_desc):
                continue
            rank = 0 if occ["label"].lower() == q else (1 if in_lbl else (2 if in_alt else 3))
        else:
            rank = 2
        results.append((rank, occ["label"], {
            "id": occ["id"],
            "uri": occ["uri"],
            "label": occ["label"],
            "isco_group": occ["isco_group"],
            "isco_group_name": occ["isco_group_name"],
            "isco_major_name": occ["isco_major_name"],
            "description": occ["description"][:280],
            "alt_labels": occ["alt_labels"][:6],
            "essential_count": occ["essential_count"],
            "optional_count": occ["optional_count"],
        }))
    results.sort(key=lambda x: (x[0], x[1]))
    return [r[2] for r in results[:limit]]


def get_esco_occupation_detail(occ_id: str) -> Optional[Dict]:
    _, idx, _ = _ensure_esco_loaded()
    occ = _esco_occ_by_id.get(occ_id)
    if not occ or not idx:
        return None
    skills_by_id = idx["skills_by_id"]
    ess = [
        {
            "id": sid,
            "label": skills_by_id[sid]["label"],
            "skill_type": skills_by_id[sid]["skill_type"],
            "reuse_level": skills_by_id[sid]["reuse_level"],
        }
        for sid in occ["essential_skill_ids"]
        if sid in skills_by_id
    ]
    opt = [
        {
            "id": sid,
            "label": skills_by_id[sid]["label"],
            "skill_type": skills_by_id[sid]["skill_type"],
            "reuse_level": skills_by_id[sid]["reuse_level"],
        }
        for sid in occ["optional_skill_ids"]
        if sid in skills_by_id
    ]
    return {
        "id": occ["id"],
        "uri": occ["uri"],
        "label": occ["label"],
        "isco_group": occ["isco_group"],
        "isco_group_name": occ["isco_group_name"],
        "isco_major_name": occ["isco_major_name"],
        "description": occ["description"],
        "alt_labels": occ["alt_labels"],
        "essential_skills": ess,
        "optional_skills": opt,
    }


def get_category_mappings() -> Dict:
    _, _, cat_map = _ensure_esco_loaded()
    return cat_map or {}
