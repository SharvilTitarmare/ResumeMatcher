"""
Phases 5, 6 & 7: Resume Classification Training, Evaluation & Artifact Saving (SkillMatch AI).

- Uses `training/processed/resumes_cleaned.csv` (2,481 cleaned resumes, 24 categories).
- Uses `StratifiedGroupKFold(n_splits=5)` grouped by `dup_group_id` so near-duplicate
  clusters NEVER leak between train and test splits.
- Trains & compares 4 real models on BOTH `clean_text_full` and `clean_text_masked`:
    1. TF-IDF + Logistic Regression (balanced)
    2. TF-IDF + Calibrated LinearSVC (balanced)
    3. TF-IDF + Complement Naive Bayes
    4. Sentence-Transformer (local paraphrase-MiniLM-L6-v2) + Logistic Regression (balanced)
- Reports REAL Accuracy, Macro Precision, Macro Recall, Macro F1, Weighted F1,
  confusion matrices, and per-category classification reports.
- Saves best pipelines + exact metadata to `models/` (never modifies original dataset).
"""

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEANED_CSV = PROJECT_ROOT / "training" / "processed" / "resumes_cleaned.csv"
MODELS_DIR = PROJECT_ROOT / "models"
REPORTS_DIR = PROJECT_ROOT / "training" / "reports"
MODELS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

TECH_TOKEN_PATTERN = r"(?u)\b[A-Za-z][A-Za-z0-9+#.\-]{1,}\b"
RANDOM_STATE = 42


def build_tfidf_vectorizer() -> TfidfVectorizer:
    return TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        max_features=20000,
        min_df=2,
        max_df=0.90,
        sublinear_tf=True,
        token_pattern=TECH_TOKEN_PATTERN,
    )


def evaluate_predictions(y_true, y_pred, labels) -> dict:
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "macro_precision": round(float(precision_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "macro_recall": round(float(recall_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "weighted_f1": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "per_category": classification_report(y_true, y_pred, labels=labels, output_dict=True, zero_division=0),
    }


def save_confusion_matrix(y_true, y_pred, labels, title: str, out_path: Path):
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    fig, ax = plt.subplots(figsize=(13, 11))
    im = ax.imshow(cm, interpolation="nearest", cmap="Blues")
    ax.figure.colorbar(im, ax=ax, shrink=0.75)
    ax.set(
        xticks=np.arange(len(labels)),
        yticks=np.arange(len(labels)),
        xticklabels=labels,
        yticklabels=labels,
        ylabel="True Category",
        xlabel="Predicted Category",
        title=title,
    )
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right", fontsize=8)
    plt.setp(ax.get_yticklabels(), fontsize=8)
    thresh = cm.max() / 2.0
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            if cm[i, j] > 0:
                ax.text(
                    j, i, format(cm[i, j], "d"),
                    ha="center", va="center", fontsize=6.5,
                    color="white" if cm[i, j] > thresh else "#0F172A",
                )
    plt.tight_layout()
    fig.savefig(out_path, dpi=140)
    plt.close(fig)


def encode_with_sentence_transformer(texts: list[str]) -> tuple[np.ndarray | None, str | None]:
    """Load locally cached SentenceTransformer (no network needed) and encode texts."""
    try:
        from sentence_transformers import SentenceTransformer

        hub = Path(os.path.expanduser("~/.cache/huggingface/hub"))
        candidates = ["sentence-transformers/all-MiniLM-L6-v2"]
        if hub.is_dir():
            for entry in hub.iterdir():
                if entry.name.startswith("models--sentence-transformers--"):
                    slug = entry.name.replace("models--sentence-transformers--", "sentence-transformers/")
                    if slug not in candidates:
                        candidates.append(slug)

        model = None
        used_name = None
        for name in candidates:
            try:
                model = SentenceTransformer(name, local_files_only=True)
                used_name = name
                break
            except Exception:
                continue

        if model is None:
            print("No local SentenceTransformer cache found; skipping embedding classifier.")
            return None, None

        print(f"Encoding {len(texts)} resumes with {used_name}...")
        # Truncate to first 2,200 chars (~350-450 tokens) to capture summary + skills + recent experience cleanly
        short_texts = [t[:2200] for t in texts]
        emb = model.encode(short_texts, batch_size=64, normalize_embeddings=True, show_progress_bar=False)
        return np.asarray(emb, dtype=np.float32), used_name
    except Exception as exc:
        print(f"SentenceTransformer encoding skipped: {exc}")
        return None, None


def run_benchmark(df: pd.DataFrame, text_col: str, labels: list[str], train_idx, test_idx, st_emb=None, st_name=None):
    X_train = df.iloc[train_idx][text_col].astype(str).tolist()
    X_test = df.iloc[test_idx][text_col].astype(str).tolist()
    y_train = df.iloc[train_idx]["category"].astype(str).to_numpy()
    y_test = df.iloc[test_idx]["category"].astype(str).to_numpy()

    candidates = {
        "TF-IDF + Logistic Regression": Pipeline([
            ("tfidf", build_tfidf_vectorizer()),
            ("clf", LogisticRegression(C=3.0, max_iter=1000, class_weight="balanced", random_state=RANDOM_STATE)),
        ]),
        "TF-IDF + LinearSVC (Calibrated)": Pipeline([
            ("tfidf", build_tfidf_vectorizer()),
            ("clf", CalibratedClassifierCV(
                LinearSVC(C=0.7, class_weight="balanced", random_state=RANDOM_STATE, max_iter=2000),
                cv=3,
                method="sigmoid",
            )),
        ]),
        "TF-IDF + ComplementNB": Pipeline([
            ("tfidf", build_tfidf_vectorizer()),
            ("clf", ComplementNB(alpha=0.5)),
        ]),
    }

    results = {}
    fitted = {}
    preds = {}

    for name, pipe in candidates.items():
        t0 = time.time()
        pipe.fit(X_train, y_train)
        y_pred = pipe.predict(X_test)
        elapsed = round(time.time() - t0, 2)
        metrics = evaluate_predictions(y_test, y_pred, labels)
        metrics["train_eval_seconds"] = elapsed
        results[name] = metrics
        fitted[name] = pipe
        preds[name] = y_pred
        print(
            f"  [{text_col}] {name:34s} | Acc={metrics['accuracy']:.4f} | "
            f"Macro-F1={metrics['macro_f1']:.4f} | Weighted-F1={metrics['weighted_f1']:.4f} ({elapsed}s)"
        )

    # Optional Sentence-Transformer embedding + Logistic Regression benchmark
    if st_emb is not None and st_name is not None:
        t0 = time.time()
        clf = LogisticRegression(C=4.0, max_iter=1000, class_weight="balanced", random_state=RANDOM_STATE)
        clf.fit(st_emb[train_idx], y_train)
        y_pred = clf.predict(st_emb[test_idx])
        elapsed = round(time.time() - t0, 2)
        label_name = f"Embeddings ({st_name.split('/')[-1]}) + LR"
        metrics = evaluate_predictions(y_test, y_pred, labels)
        metrics["train_eval_seconds"] = elapsed
        results[label_name] = metrics
        preds[label_name] = y_pred
        print(
            f"  [{text_col}] {label_name:34s} | Acc={metrics['accuracy']:.4f} | "
            f"Macro-F1={metrics['macro_f1']:.4f} | Weighted-F1={metrics['weighted_f1']:.4f} ({elapsed}s)"
        )

    # Pick best standalone TF-IDF pipeline by Macro-F1 (fast, self-contained joblib artifact for FastAPI)
    tfidf_names = [k for k in fitted.keys()]
    best_tfidf_name = max(tfidf_names, key=lambda n: (results[n]["macro_f1"], results[n]["accuracy"]))
    return results, fitted, preds, best_tfidf_name, y_test


def save_comparison_chart(full_res: dict, masked_res: dict, out_path: Path):
    models = list(full_res.keys())
    x = np.arange(len(models))
    width = 0.2

    fig, ax = plt.subplots(figsize=(12.5, 5.8))
    ax.bar(x - 1.5 * width, [full_res[m]["accuracy"] * 100 for m in models], width, label="Full Text — Accuracy", color="#4338CA")
    ax.bar(x - 0.5 * width, [full_res[m]["macro_f1"] * 100 for m in models], width, label="Full Text — Macro F1", color="#818CF8")
    ax.bar(x + 0.5 * width, [masked_res[m]["accuracy"] * 100 for m in models], width, label="Masked Text — Accuracy", color="#0D9488")
    ax.bar(x + 1.5 * width, [masked_res[m]["macro_f1"] * 100 for m in models], width, label="Masked Text — Macro F1", color="#5EEAD4")

    for i, m in enumerate(models):
        for offset, val in [
            (-1.5 * width, full_res[m]["accuracy"] * 100),
            (-0.5 * width, full_res[m]["macro_f1"] * 100),
            (0.5 * width, masked_res[m]["accuracy"] * 100),
            (1.5 * width, masked_res[m]["macro_f1"] * 100),
        ]:
            ax.text(i + offset, val + 1.0, f"{val:.1f}", ha="center", va="bottom", fontsize=7.5)

    ax.set_xticks(x)
    ax.set_xticklabels(models, rotation=12, ha="right", fontsize=9)
    ax.set_ylim(0, 100)
    ax.set_ylabel("Score (%)")
    ax.set_title("Resume Classifier Comparison: Full Text vs. Category-Masked Text (Leakage Control)")
    ax.legend(ncol=2, loc="upper right", frameon=True, facecolor="#FFFFFF")
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def main():
    df = pd.read_csv(CLEANED_CSV, dtype={"ID": str})
    labels = sorted(df["category"].unique().tolist())
    groups = df["dup_group_id"].to_numpy()
    y_all = df["category"].to_numpy()

    # 80/20 grouped stratified split using first fold of StratifiedGroupKFold(n_splits=5)
    sgkf = StratifiedGroupKFold(n_splits=5)
    train_idx, test_idx = next(sgkf.split(df, y_all, groups))

    # Sanity check: ZERO group overlap between train and test!
    overlap = set(groups[train_idx]).intersection(set(groups[test_idx]))
    assert len(overlap) == 0, f"Data leakage! Overlapping dup_group_ids: {overlap}"
    print(f"StratifiedGroupKFold split: train={len(train_idx)} | test={len(test_idx)} | group overlap={len(overlap)}")

    # Encode embeddings once for full & masked benchmarks
    print("\n--- Optional Semantic Embedding Benchmark ---")
    emb_full, st_name = encode_with_sentence_transformer(df["clean_text_full"].astype(str).tolist())
    emb_masked, _ = encode_with_sentence_transformer(df["clean_text_masked"].astype(str).tolist()) if emb_full is not None else (None, None)

    print("\n--- Training & Evaluating on clean_text_full ---")
    full_res, full_fitted, full_preds, best_full_name, y_test = run_benchmark(
        df, "clean_text_full", labels, train_idx, test_idx, st_emb=emb_full, st_name=st_name
    )

    print("\n--- Training & Evaluating on clean_text_masked (Leakage Control) ---")
    masked_res, masked_fitted, masked_preds, best_masked_name, _ = run_benchmark(
        df, "clean_text_masked", labels, train_idx, test_idx, st_emb=emb_masked, st_name=st_name
    )

    # Save charts
    save_comparison_chart(full_res, masked_res, REPORTS_DIR / "eval_model_comparison.png")
    save_confusion_matrix(
        y_test,
        full_preds[best_full_name],
        labels,
        f"Confusion Matrix (Full Text) — {best_full_name}",
        REPORTS_DIR / "eval_confusion_matrix_full.png",
    )
    save_confusion_matrix(
        y_test,
        masked_preds[best_masked_name],
        labels,
        f"Confusion Matrix (Masked Text / Leakage-Free) — {best_masked_name}",
        REPORTS_DIR / "eval_confusion_matrix_masked.png",
    )

    # Save best TF-IDF pipelines using Joblib
    full_model_path = MODELS_DIR / "resume_classifier.pkl"
    masked_model_path = MODELS_DIR / "resume_classifier_masked.pkl"
    joblib.dump(full_fitted[best_full_name], full_model_path)
    joblib.dump(masked_fitted[best_masked_name], masked_model_path)

    # Compact per-category report for best full & masked models
    def strip_summary_keys(d: dict) -> dict:
        return {k: {m: round(float(val), 4) for m, val in v.items()} for k, v in d.items() if isinstance(v, dict)}

    metadata = {
        "model_task": "resume_category_classification",
        "scope_note": (
            "Predicts one of 24 broad job categories from resume text. "
            "This is NOT a supervised resume-to-job-description matching model."
        ),
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset": {
            "source": "Kaggle Resume Dataset (Resume.csv)",
            "cleaned_rows": int(len(df)),
            "train_rows": int(len(train_idx)),
            "test_rows": int(len(test_idx)),
            "categories": labels,
            "split_strategy": "StratifiedGroupKFold(n_splits=5), fold 0, grouped by dup_group_id (zero group overlap)",
        },
        "primary_model": {
            "filename": full_model_path.name,
            "algorithm": best_full_name,
            "text_mode": "clean_text_full",
            "metrics": {k: v for k, v in full_res[best_full_name].items() if k != "per_category"},
        },
        "masked_model": {
            "filename": masked_model_path.name,
            "algorithm": best_masked_name,
            "text_mode": "clean_text_masked",
            "metrics": {k: v for k, v in masked_res[best_masked_name].items() if k != "per_category"},
        },
        "all_models_full": {
            name: {k: v for k, v in m.items() if k != "per_category"}
            for name, m in full_res.items()
        },
        "all_models_masked": {
            name: {k: v for k, v in m.items() if k != "per_category"}
            for name, m in masked_res.items()
        },
        "embedding_model_tested": st_name,
    }
    meta_path = MODELS_DIR / "model_metadata.json"
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    # Full evaluation report JSON (includes per-category breakdown)
    eval_json = {
        **metadata,
        "best_full_per_category": strip_summary_keys(full_res[best_full_name]["per_category"]),
        "best_masked_per_category": strip_summary_keys(masked_res[best_masked_name]["per_category"]),
    }
    eval_json_path = REPORTS_DIR / "phase6_evaluation_results.json"
    eval_json_path.write_text(json.dumps(eval_json, indent=2), encoding="utf-8")

    # Markdown report
    md = [
        "# Phases 5 & 6: Resume Classification Training & Evaluation Report",
        "",
        f"**Dataset:** `training/processed/resumes_cleaned.csv` ({len(df):,} rows, 24 categories)  ",
        f"**Split:** `StratifiedGroupKFold(n_splits=5)` fold 0 — Train: **{len(train_idx):,}**, Test: **{len(test_idx):,}**, near-duplicate group overlap: **0**",
        "",
        "> **Scope Note:** These models perform **resume category classification** (24 broad categories). They are **not** supervised resume-to-job-description matching models.",
        "",
        "## Model Comparison — `clean_text_full` (Standard Resume Text)",
        "",
        "| Model | Accuracy | Macro Precision | Macro Recall | Macro F1 | Weighted F1 | Time (s) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, m in full_res.items():
        mark = " **★ Best TF-IDF**" if name == best_full_name else ""
        md.append(
            f"| {name}{mark} | {m['accuracy']*100:.2f}% | {m['macro_precision']*100:.2f}% | "
            f"{m['macro_recall']*100:.2f}% | {m['macro_f1']*100:.2f}% | {m['weighted_f1']*100:.2f}% | {m['train_eval_seconds']} |"
        )

    md.extend([
        "",
        "## Model Comparison — `clean_text_masked` (Leakage-Controlled Benchmark)",
        "",
        "| Model | Accuracy | Macro Precision | Macro Recall | Macro F1 | Weighted F1 | Time (s) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    for name, m in masked_res.items():
        mark = " **★ Best TF-IDF**" if name == best_masked_name else ""
        md.append(
            f"| {name}{mark} | {m['accuracy']*100:.2f}% | {m['macro_precision']*100:.2f}% | "
            f"{m['macro_recall']*100:.2f}% | {m['macro_f1']*100:.2f}% | {m['weighted_f1']*100:.2f}% | {m['train_eval_seconds']} |"
        )

    md.extend([
        "",
        "## Per-Category Performance (Best Full-Text Model: " + best_full_name + ")",
        "",
        "| Category | Precision | Recall | F1-Score | Support |",
        "|---|---:|---:|---:|---:|",
    ])
    for cat in labels:
        row = full_res[best_full_name]["per_category"].get(cat, {})
        md.append(
            f"| `{cat}` | {row.get('precision', 0)*100:.1f}% | {row.get('recall', 0)*100:.1f}% | "
            f"{row.get('f1-score', 0)*100:.1f}% | {int(row.get('support', 0))} |"
        )

    md.extend([
        "",
        "## Saved Artifacts",
        "",
        f"- `models/resume_classifier.pkl` ({full_model_path.stat().st_size / (1024*1024):.2f} MB) — {best_full_name} (`clean_text_full`)",
        f"- `models/resume_classifier_masked.pkl` ({masked_model_path.stat().st_size / (1024*1024):.2f} MB) — {best_masked_name} (`clean_text_masked`)",
        "- `models/model_metadata.json` — model metadata & verified metrics",
        "- `training/reports/eval_model_comparison.png`",
        "- `training/reports/eval_confusion_matrix_full.png`",
        "- `training/reports/eval_confusion_matrix_masked.png`",
    ])
    rep_md_path = REPORTS_DIR / "phase6_evaluation_report.md"
    rep_md_path.write_text("\n".join(md), encoding="utf-8")

    print(f"\nSaved best full model:   {full_model_path} ({best_full_name})")
    print(f"Saved best masked model: {masked_model_path} ({best_masked_name})")
    print(f"Saved metadata:          {meta_path}")
    print(f"Saved evaluation report: {rep_md_path}")


if __name__ == "__main__":
    main()
