"""
Phase 7: Standalone Inference & Load Verification Script (SkillMatch AI).

Verifies that saved artifacts inside `models/` load cleanly in a fresh Python process
and runs predictions on 6 diverse sample resume texts.
"""

import json
import sys
from pathlib import Path

import joblib

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = PROJECT_ROOT / "models"
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.utils.ml_pipeline import (  # noqa: E402
    extract_esco_skills,
    recommend_esco_occupations,
)

SAMPLE_RESUMES = [
    (
        "Python / FastAPI Backend Resume",
        "Senior Python Backend Developer with 5 years experience building scalable REST APIs "
        "using FastAPI, Django, SQLAlchemy, PostgreSQL, Redis, Docker, Kubernetes, AWS, and Pytest. "
        "Strong experience with CI/CD pipelines, Linux, Git, and automated unit testing.",
    ),
    (
        "Corporate Accountant Resume",
        "Certified Public Accountant with 7 years experience managing general ledger reconciliation, "
        "GAAP financial reporting, accounts payable and receivable, tax preparation, QuickBooks, SAP, "
        "audit support, payroll compliance, and monthly budget variance analysis in Excel.",
    ),
    (
        "Executive Chef Resume",
        "Executive Chef specializing in fine dining menu design, food safety HACCP compliance, "
        "kitchen brigade management, inventory cost control, vendor procurement, banquet catering, "
        "saute and pastry stations, and culinary staff training for 200-seat restaurants.",
    ),
    (
        "Human Resources Specialist Resume",
        "HR Specialist managing full-cycle talent acquisition, employee onboarding, benefits administration, "
        "performance reviews, conflict resolution, HRIS Workday maintenance, labor law compliance, "
        "diversity initiatives, and employee retention programs.",
    ),
    (
        "Digital Marketing & Social Media Resume",
        "Digital Media Strategist experienced in SEO, SEM, Google Analytics, paid social campaigns, "
        "content marketing calendars, email automation, brand storytelling, Adobe Creative Suite, "
        "copywriting, and conversion rate optimization across B2C e-commerce channels.",
    ),
    (
        "Registered Healthcare / Nursing Resume",
        "Clinical Healthcare Specialist with 6 years experience in patient care assessment, "
        "electronic health records EHR documentation, medication administration, infection control, "
        "vital signs monitoring, emergency triage, HIPAA compliance, and interdisciplinary care planning.",
    ),
]


def main():
    model_path = MODELS_DIR / "resume_classifier.pkl"
    meta_path = MODELS_DIR / "model_metadata.json"

    if not model_path.exists():
        raise FileNotFoundError(f"Saved model missing: {model_path}")

    clf = joblib.load(model_path)
    meta = json.loads(meta_path.read_text(encoding="utf-8"))

    print(f"Loaded model: {model_path.name}")
    print(f"Algorithm:    {meta['primary_model']['algorithm']}")
    print(f"Full metrics: {meta['primary_model']['metrics']}")
    print(f"Masked metrics: {meta['masked_model']['metrics']}")
    print("=" * 80)

    classes = list(clf.classes_)
    for title, text in SAMPLE_RESUMES:
        probs = clf.predict_proba([text])[0]
        top3_idx = probs.argsort()[::-1][:3]
        top3 = [(classes[i], round(float(probs[i]) * 100, 1)) for i in top3_idx]
        esco_skills = extract_esco_skills(text, max_skills=12)
        occs = recommend_esco_occupations(esco_skills, predicted_category=top3[0][0], top_k=2)

        print(f"\nSample: {title}")
        print(f"  Input:     {text[:110]}...")
        print(f"  Predicted: {top3[0][0]} ({top3[0][1]}% confidence)")
        print(f"  Top 3:     {top3}")
        print(f"  ESCO skills ({len(esco_skills)}): {[s['label'] for s in esco_skills[:6]]}")
        print(f"  Top ESCO occs: {[(o['label'], o['alignment_score']) for o in occs]}")

    print("\nALL 6 SAMPLE INFERENCE CHECKS COMPLETED SUCCESSFULLY.")


if __name__ == "__main__":
    main()
