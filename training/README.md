# SkillMatch AI — ML Training & ESCO Knowledge Pipeline

This directory contains the reproducible, modular training, EDA, ESCO integration, and verification pipeline for **SkillMatch AI**.

> **Honest Scope Statement:**  
> The trained models saved here perform **resume category classification** across 24 broad job categories using the Kaggle `Resume.csv` dataset.  
> **They are NOT supervised resume-to-job-description matching models**, because neither `Resume.csv` nor ESCO contains labelled resume–JD relevance pairs.  
> Occupation recommendations use **IDF-weighted overlap** of extracted ESCO skills against ESCO's official essential (75%) and optional (25%) skill lists.

---

## 1. Datasets Used (Preserved Untouched in `dataset/`)

1. **Kaggle Resume Dataset (`dataset/archive (6)/Resume/Resume.csv`)** — `2,484` rows × `4` columns (`ID`, `Resume_str`, `Resume_html`, `Category`), `24` categories, plus `2,484` matching PDF files.
2. **ESCO v1.0.8 Classification (`dataset/*.csv`)** — `2,942` occupations, `13,485` skills/knowledge entries (`12,983` with `altLabels` synonyms), `114,393` occupation–skill links (`60,192` essential, `54,201` optional), `5,971` skill–skill links, and `619` ISCO groups.

---

## 2. Pipeline Scripts & Phases

| Script | Phase | Purpose |
|---|---|---|
| `inspect_dataset.py` | Phase 1 | Read-only inspection of the 13 ESCO v1.0.8 CSV files |
| `inspect_resume_dataset.py` | Phase 1 | Read-only inspection of `Resume.csv`, quality checks, leakage & ESCO compatibility |
| `preprocess_data.py` | Phase 2 | Unicode/mojibake cleanup, placeholder removal, tech token preservation (`C++`, `C#`, `.NET`, `SQL`, etc.), deduplication, near-duplicate clustering (`dup_group_id`), creates `clean_text_full` & `clean_text_masked` |
| `eda_analysis.py` | Phase 3 | Generates 6 visualizations & EDA summary inside `training/reports/` |
| `build_esco_kb.py` | Phase 4 | Builds `models/esco_knowledge_base.json`, `models/esco_skill_index.pkl`, and `models/esco_category_mapping.json` |
| `train_models.py` | Phases 5–7 | Trains & compares `Logistic Regression`, `LinearSVC (Calibrated)`, `ComplementNB`, and local Sentence-Transformer embeddings + LR using `StratifiedGroupKFold(n_splits=5)` (zero near-dup group overlap!) on **both** `clean_text_full` and `clean_text_masked` |
| `test_saved_model.py` | Phase 7 | Fresh-process verification of loading saved artifacts & running inference on 6 sample resumes |

---

## 3. How to Retrain Everything

From the project root (`SkillMatch/`):

```powershell
python training/preprocess_data.py
python training/eda_analysis.py
python training/build_esco_kb.py
python training/train_models.py
python training/test_saved_model.py
```

---

## 4. Saved Artifacts (`models/`)

- `resume_classifier.pkl` — Best TF-IDF pipeline trained on `clean_text_full` (for real resumes that normally include headlines/titles)
- `resume_classifier_masked.pkl` — Best TF-IDF pipeline trained on `clean_text_masked` (leakage-controlled benchmark)
- `model_metadata.json` — Exact verified evaluation metrics for every tested model
- `esco_knowledge_base.json` — `2,942` occupations + `13,485` skills + ISCO hierarchy metadata
- `esco_skill_index.pkl` — Fast inverted first-word lookup over `79,105` unique normalized skill & synonym terms
- `esco_category_mapping.json` — Transparent mapping of all 24 `Resume.csv` categories → ESCO/ISCO clusters

Exact metrics and confusion matrices are saved in `training/reports/phase6_evaluation_report.md` and `training/reports/phase6_evaluation_results.json`.

---

## 5. Loading the Model in FastAPI

The backend already integrates these artifacts in `backend/app/utils/ml_pipeline.py` and exposes them via `backend/app/routers/intelligence.py`:

```python
import joblib
clf = joblib.load("models/resume_classifier.pkl")
probs = clf.predict_proba(["Senior Python FastAPI developer..."])[0]
```

API endpoints:
- `GET /api/intelligence/status`
- `GET /api/intelligence/model-metrics`
- `POST /api/intelligence/classify`
- `POST /api/intelligence/analyze-resume/{resume_id}`
- `GET /api/intelligence/esco/skills?q=python`
- `GET /api/intelligence/esco/occupations?q=software`
- `GET /api/intelligence/esco/occupations/{occ_id}`
- `GET /api/intelligence/esco/categories`
