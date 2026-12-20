# Phases 5 & 6: Resume Classification Training & Evaluation Report

**Dataset:** `training/processed/resumes_cleaned.csv` (2,481 rows, 24 categories)  
**Split:** `StratifiedGroupKFold(n_splits=5)` fold 0 — Train: **1,984**, Test: **497**, near-duplicate group overlap: **0**

> **Scope Note:** These models perform **resume category classification** (24 broad categories). They are **not** supervised resume-to-job-description matching models.

## Model Comparison — `clean_text_full` (Standard Resume Text)

| Model | Accuracy | Macro Precision | Macro Recall | Macro F1 | Weighted F1 | Time (s) |
|---|---:|---:|---:|---:|---:|---:|
| TF-IDF + Logistic Regression | 67.20% | 62.64% | 62.49% | 61.35% | 65.51% | 8.44 |
| TF-IDF + LinearSVC (Calibrated) **★ Best TF-IDF** | 70.62% | 67.35% | 66.04% | 65.57% | 69.50% | 5.09 |
| TF-IDF + ComplementNB | 60.16% | 59.66% | 55.63% | 52.37% | 55.99% | 3.79 |
| Embeddings (paraphrase-MiniLM-L6-v2) + LR | 70.42% | 65.76% | 66.57% | 65.76% | 69.57% | 0.21 |

## Model Comparison — `clean_text_masked` (Leakage-Controlled Benchmark)

| Model | Accuracy | Macro Precision | Macro Recall | Macro F1 | Weighted F1 | Time (s) |
|---|---:|---:|---:|---:|---:|---:|
| TF-IDF + Logistic Regression | 61.57% | 57.45% | 57.48% | 56.58% | 60.18% | 6.23 |
| TF-IDF + LinearSVC (Calibrated) **★ Best TF-IDF** | 63.18% | 58.86% | 59.00% | 58.08% | 61.73% | 5.11 |
| TF-IDF + ComplementNB | 56.14% | 55.22% | 51.94% | 48.54% | 51.79% | 4.02 |
| Embeddings (paraphrase-MiniLM-L6-v2) + LR | 48.29% | 46.09% | 46.36% | 45.43% | 47.43% | 0.21 |

## Per-Category Performance (Best Full-Text Model: TF-IDF + LinearSVC (Calibrated))

| Category | Precision | Recall | F1-Score | Support |
|---|---:|---:|---:|---:|
| `ACCOUNTANT` | 84.0% | 87.5% | 85.7% | 24 |
| `ADVOCATE` | 75.0% | 62.5% | 68.2% | 24 |
| `AGRICULTURE` | 62.5% | 41.7% | 50.0% | 12 |
| `APPAREL` | 57.1% | 42.1% | 48.5% | 19 |
| `ARTS` | 63.6% | 33.3% | 43.8% | 21 |
| `AUTOMOBILE` | 66.7% | 25.0% | 36.4% | 8 |
| `AVIATION` | 87.0% | 83.3% | 85.1% | 24 |
| `BANKING` | 61.3% | 82.6% | 70.4% | 23 |
| `BPO` | 0.0% | 0.0% | 0.0% | 4 |
| `BUSINESS-DEVELOPMENT` | 82.6% | 79.2% | 80.9% | 24 |
| `CHEF` | 78.3% | 78.3% | 78.3% | 23 |
| `CONSTRUCTION` | 79.2% | 82.6% | 80.9% | 23 |
| `CONSULTANT` | 42.1% | 34.8% | 38.1% | 23 |
| `DESIGNER` | 73.1% | 86.4% | 79.2% | 22 |
| `DIGITAL-MEDIA` | 75.0% | 63.2% | 68.6% | 19 |
| `ENGINEERING` | 67.7% | 87.5% | 76.4% | 24 |
| `FINANCE` | 77.8% | 60.9% | 68.3% | 23 |
| `FITNESS` | 73.1% | 82.6% | 77.6% | 23 |
| `HEALTHCARE` | 56.7% | 73.9% | 64.2% | 23 |
| `HR` | 82.6% | 86.4% | 84.4% | 22 |
| `INFORMATION-TECHNOLOGY` | 80.8% | 87.5% | 84.0% | 24 |
| `PUBLIC-RELATIONS` | 69.0% | 90.9% | 78.4% | 22 |
| `SALES` | 44.0% | 47.8% | 45.8% | 23 |
| `TEACHER` | 77.3% | 85.0% | 81.0% | 20 |

## Saved Artifacts

- `models/resume_classifier.pkl` (11.81 MB) — TF-IDF + LinearSVC (Calibrated) (`clean_text_full`)
- `models/resume_classifier_masked.pkl` (11.81 MB) — TF-IDF + LinearSVC (Calibrated) (`clean_text_masked`)
- `models/model_metadata.json` — model metadata & verified metrics
- `training/reports/eval_model_comparison.png`
- `training/reports/eval_confusion_matrix_full.png`
- `training/reports/eval_confusion_matrix_masked.png`