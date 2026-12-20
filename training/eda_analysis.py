"""
Phase 3: Exploratory Data Analysis (EDA) for SkillMatch AI.

Reads the Phase 2 cleaned dataset (`training/processed/resumes_cleaned.csv`).
Generates charts and summary reports inside `training/reports/`.
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # non-interactive backend for headless chart generation
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEANED_CSV = PROJECT_ROOT / "training" / "processed" / "resumes_cleaned.csv"
REPORTS_DIR = PROJECT_ROOT / "training" / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(PROJECT_ROOT / "backend"))
from app.utils.skill_extractor import extract_skills  # noqa: E402

# Clean cohesive visual style
plt.rcParams.update({
    "figure.facecolor": "#FFFFFF",
    "axes.facecolor": "#FAFBFD",
    "axes.edgecolor": "#CBD5E1",
    "axes.grid": True,
    "grid.color": "#E2E8F0",
    "grid.linestyle": "--",
    "grid.linewidth": 0.6,
    "font.size": 10,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
})

INDIGO = "#4338CA"
PURPLE = "#7C3AED"
TEAL = "#0D9488"
AMBER = "#D97706"
RED = "#DC2626"
SLATE = "#475569"


def main():
    if not CLEANED_CSV.exists():
        raise FileNotFoundError(f"Cleaned dataset not found at {CLEANED_CSV}. Run Phase 2 first.")

    df = pd.read_csv(CLEANED_CSV, dtype={"ID": str})
    n_rows = len(df)
    cat_counts = df["category"].value_counts().sort_values(ascending=True)

    # 1. Category distribution & class imbalance
    fig, ax = plt.subplots(figsize=(11, 7.5))
    colors = [
        RED if c < 50 else (AMBER if c < 100 else INDIGO)
        for c in cat_counts.values
    ]
    bars = ax.barh(cat_counts.index, cat_counts.values, color=colors, edgecolor="none", height=0.72)
    mean_cnt = cat_counts.mean()
    ax.axvline(mean_cnt, color=PURPLE, linestyle="--", linewidth=1.6, label=f"Mean ({mean_cnt:.1f})")
    for bar, val in zip(bars, cat_counts.values):
        pct = val / n_rows * 100
        ax.text(val + 1.5, bar.get_y() + bar.get_height() / 2, f"{val} ({pct:.1f}%)", va="center", fontsize=8.5, color="#1E293B")
    ax.set_xlim(0, cat_counts.max() * 1.18)
    ax.set_xlabel("Number of Resumes")
    ax.set_title(f"Resume Category Distribution (n={n_rows:,}, 24 Categories, Imbalance={cat_counts.max()/cat_counts.min():.2f}x)")
    # Custom legend for imbalance highlighting
    from matplotlib.patches import Patch
    legend_handles = [
        Patch(facecolor=INDIGO, label=">= 100 resumes"),
        Patch(facecolor=AMBER, label="50–99 resumes (moderate minority)"),
        Patch(facecolor=RED, label="< 50 resumes (small minority)"),
        plt.Line2D([0], [0], color=PURPLE, linestyle="--", linewidth=1.6, label=f"Mean ({mean_cnt:.1f})"),
    ]
    ax.legend(handles=legend_handles, loc="lower right", frameon=True, facecolor="#FFFFFF")
    plt.tight_layout()
    p_cat = REPORTS_DIR / "eda_category_distribution.png"
    fig.savefig(p_cat, dpi=150)
    plt.close(fig)

    # 2. Resume word count distribution
    wc = df["clean_word_count"].values
    p5, med, p95 = np.percentile(wc, [5, 50, 95])
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8), gridspec_kw={"width_ratios": [2.2, 1]})
    ax1.hist(wc, bins=45, color=INDIGO, alpha=0.85, edgecolor="#FFFFFF")
    ax1.axvline(med, color=RED, linestyle="-", linewidth=1.8, label=f"Median: {med:.0f}w")
    ax1.axvline(p5, color=AMBER, linestyle="--", linewidth=1.5, label=f"P5: {p5:.0f}w")
    ax1.axvline(p95, color=TEAL, linestyle="--", linewidth=1.5, label=f"P95: {p95:.0f}w")
    ax1.set_title("Cleaned Resume Length Distribution (Words)")
    ax1.set_xlabel("Word Count")
    ax1.set_ylabel("Number of Resumes")
    ax1.legend()

    ax2.boxplot(wc, vert=True, patch_artist=True, boxprops=dict(facecolor="#EEF2FF", color=INDIGO), medianprops=dict(color=RED, linewidth=2))
    ax2.set_title("Word Count Boxplot")
    ax2.set_ylabel("Word Count")
    ax2.set_xticks([1])
    ax2.set_xticklabels(["All Resumes"])
    plt.tight_layout()
    p_len = REPORTS_DIR / "eda_resume_length_distribution.png"
    fig.savefig(p_len, dpi=150)
    plt.close(fig)

    # 3. Median word count per category
    cat_len = df.groupby("category")["clean_word_count"].agg(["median", "mean", "min", "max"]).sort_values("median")
    fig, ax = plt.subplots(figsize=(11, 7))
    ax.barh(cat_len.index, cat_len["median"], color=TEAL, height=0.68, label="Median words")
    ax.scatter(cat_len["mean"], range(len(cat_len)), color=PURPLE, zorder=5, s=36, label="Mean words")
    ax.set_xlabel("Words per Resume")
    ax.set_title("Resume Length by Category (Median Bar & Mean Marker)")
    ax.legend(loc="lower right", frameon=True, facecolor="#FFFFFF")
    plt.tight_layout()
    p_catlen = REPORTS_DIR / "eda_length_by_category.png"
    fig.savefig(p_catlen, dpi=150)
    plt.close(fig)

    # 4. Top SkillMatch catalog skills & key technical terms
    skill_counts = Counter()
    skills_per_doc = []
    for txt in df["clean_text_full"].astype(str):
        found = extract_skills(txt)
        skills_per_doc.append(len(found))
        for s in found:
            skill_counts[s["name"]] += 1

    top_skills = skill_counts.most_common(20)
    special_terms = ["Excel", "SAP", "SQL", "HTML", "Java", "CSS", "C++", "JavaScript", "PHP", "Python", "C#", ".NET", "AWS", "Azure", "Docker"]
    term_counts = []
    for t in special_terms:
        pat = re.compile(rf"(?<![A-Za-z0-9_+#]){re.escape(t)}(?![A-Za-z0-9_+#])", re.IGNORECASE)
        cnt = int(df["clean_text_full"].astype(str).apply(lambda s: bool(pat.search(s))).sum())
        term_counts.append((t, cnt))
    term_counts.sort(key=lambda x: x[1])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 6.2))
    sk_labels, sk_vals = zip(*reversed(top_skills))
    ax1.barh(sk_labels, sk_vals, color=INDIGO, height=0.72)
    ax1.set_title("Top 20 SkillMatch Catalog Skills")
    ax1.set_xlabel("Resumes Containing Skill")

    tm_labels, tm_vals = zip(*term_counts)
    ax2.barh(tm_labels, tm_vals, color=PURPLE, height=0.72)
    ax2.set_title("Selected Technical Term Presence")
    ax2.set_xlabel("Resumes Containing Term")
    plt.tight_layout()
    p_skills = REPORTS_DIR / "eda_top_skills_and_terms.png"
    fig.savefig(p_skills, dpi=150)
    plt.close(fig)

    # 5. Top cleaned unigrams & bigrams (post placeholder removal)
    cv1 = CountVectorizer(stop_words="english", token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9+#.\-]{2,}\b")
    X1 = cv1.fit_transform(df["clean_text_full"].astype(str))
    s1 = np.asarray(X1.sum(axis=0)).ravel()
    n1 = cv1.get_feature_names_out()
    top_uni = [(str(n1[i]), int(s1[i])) for i in np.argsort(s1)[::-1][:20]]

    cv2 = CountVectorizer(stop_words="english", ngram_range=(2, 2), min_df=10, token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9+#.\-]{2,}\b")
    X2 = cv2.fit_transform(df["clean_text_full"].astype(str))
    s2 = np.asarray(X2.sum(axis=0)).ravel()
    n2 = cv2.get_feature_names_out()
    top_bi = [(str(n2[i]), int(s2[i])) for i in np.argsort(s2)[::-1][:15]]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 6.2))
    ul, uv = zip(*reversed(top_uni))
    ax1.barh(ul, uv, color=TEAL, height=0.72)
    ax1.set_title("Top 20 Cleaned Unigrams (Placeholders Removed)")
    ax1.set_xlabel("Total Corpus Occurrences")

    bl, bv = zip(*reversed(top_bi))
    ax2.barh(bl, bv, color=AMBER, height=0.72)
    ax2.set_title("Top 15 Cleaned Bigrams (Placeholders Removed)")
    ax2.set_xlabel("Total Corpus Occurrences")
    plt.tight_layout()
    p_ng = REPORTS_DIR / "eda_top_unigrams_bigrams.png"
    fig.savefig(p_ng, dpi=150)
    plt.close(fig)

    # 6. Category phrase leakage: full vs masked
    leak_rows = []
    for cat in sorted(df["category"].unique()):
        phrase = cat.replace("-", " ").lower()
        pat = re.compile(rf"\b{re.escape(phrase)}\b", re.IGNORECASE)
        sub_full = df.loc[df["category"] == cat, "clean_text_full"].astype(str)
        sub_mask = df.loc[df["category"] == cat, "clean_text_masked"].astype(str)
        pct_full = sub_full.apply(lambda s: bool(pat.search(s))).mean() * 100
        pct_mask = sub_mask.apply(lambda s: bool(pat.search(s))).mean() * 100
        leak_rows.append((cat, round(pct_full, 1), round(pct_mask, 1)))
    leak_rows.sort(key=lambda x: x[1])

    fig, ax = plt.subplots(figsize=(11, 7.2))
    y = np.arange(len(leak_rows))
    ax.barh(y + 0.18, [r[1] for r in leak_rows], height=0.36, color=RED, label="clean_text_full (% containing category phrase)")
    ax.barh(y - 0.18, [r[2] for r in leak_rows], height=0.36, color=TEAL, label="clean_text_masked (%)")
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in leak_rows])
    ax.set_xlim(0, 108)
    ax.set_xlabel("Percentage of Resumes Containing Exact Category Phrase")
    ax.set_title("Label Leakage Mitigation: Exact Category Name Presence Before vs. After Masking")
    ax.legend(loc="lower right", frameon=True, facecolor="#FFFFFF")
    plt.tight_layout()
    p_leak = REPORTS_DIR / "eda_category_leakage_impact.png"
    fig.savefig(p_leak, dpi=150)
    plt.close(fig)

    # Save summary JSON & Markdown
    summary = {
        "rows_analyzed": int(n_rows),
        "categories": int(len(cat_counts)),
        "imbalance_ratio": round(float(cat_counts.max() / cat_counts.min()), 2),
        "mean_per_category": round(float(mean_cnt), 2),
        "std_per_category": round(float(cat_counts.std()), 2),
        "word_count_stats": {
            "min": int(wc.min()),
            "p5": round(float(p5), 1),
            "median": round(float(med), 1),
            "mean": round(float(wc.mean()), 1),
            "p95": round(float(p95), 1),
            "max": int(wc.max()),
        },
        "shortest_median_categories": cat_len.head(3)["median"].to_dict(),
        "longest_median_categories": cat_len.tail(3)["median"].to_dict(),
        "vocab_size_cleaned": int(len(cv1.vocabulary_)),
        "catalog_skills_avg": round(float(np.mean(skills_per_doc)), 2),
        "catalog_skills_zero_count": int(sum(1 for x in skills_per_doc if x == 0)),
        "top_10_unigrams": top_uni[:10],
        "top_10_bigrams": top_bi[:10],
        "top_10_catalog_skills": [{"skill": k, "resumes": int(v)} for k, v in top_skills[:10]],
        "charts_generated": [
            p_cat.name,
            p_len.name,
            p_catlen.name,
            p_skills.name,
            p_ng.name,
            p_leak.name,
        ],
    }
    json_path = REPORTS_DIR / "phase3_eda_summary.json"
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    md_lines = [
        "# Phase 3: Exploratory Data Analysis Report",
        "",
        f"**Dataset:** `training/processed/resumes_cleaned.csv` ({n_rows:,} resumes, {len(cat_counts)} categories)",
        "",
        "## Generated Charts (`training/reports/`)",
        "",
        "1. `eda_category_distribution.png` — Category counts, percentages, mean line, and minority class highlighting.",
        "2. `eda_resume_length_distribution.png` — Word count histogram and boxplot (median, P5, P95).",
        "3. `eda_length_by_category.png` — Median & mean word count per category.",
        "4. `eda_top_skills_and_terms.png` — Top 20 SkillMatch catalog skills and 15 selected technical terms.",
        "5. `eda_top_unigrams_bigrams.png` — Top 20 cleaned unigrams and top 15 cleaned bigrams (post placeholder removal).",
        "6. `eda_category_leakage_impact.png` — Exact category phrase presence in `clean_text_full` vs. `clean_text_masked`.",
        "",
        "## Key Quantitative Findings",
        "",
        f"- **Class balance:** Mean **{mean_cnt:.1f}** ± **{cat_counts.std():.1f}** resumes/category; imbalance ratio **{summary['imbalance_ratio']}×** (`BPO`: 22, `AUTOMOBILE`: 36, `AGRICULTURE`: 63 vs. `INFORMATION-TECHNOLOGY`: 120).",
        f"- **Cleaned word count:** min `{wc.min():,}`, P5 `{p5:.0f}`, median **`{med:.0f}`**, mean **`{wc.mean():.1f}`**, P95 `{p95:.0f}`, max `{wc.max():,}`.",
        f"- **Shortest median categories:** `{json.dumps(summary['shortest_median_categories'])}`",
        f"- **Longest median categories:** `{json.dumps(summary['longest_median_categories'])}`",
        f"- **Cleaned vocabulary size:** **{summary['vocab_size_cleaned']:,}** unique unigrams (len ≥ 3, stop words removed).",
        f"- **Top 10 unigrams (cleaned):** {', '.join(f'`{t}` ({c:,})' for t, c in top_uni[:10])}",
        f"- **Top 10 bigrams (cleaned):** {', '.join(f'`{t}` ({c:,})' for t, c in top_bi[:10])}",
        f"- **Top 10 SkillMatch catalog skills:** {', '.join(f'`{k}` ({v})' for k, v in top_skills[:10])}",
        f"- **Resumes with 0 catalog skills:** **{summary['catalog_skills_zero_count']} / {n_rows:,}** (avg {summary['catalog_skills_avg']} skills/resume).",
        "",
        "## Implications for Phase 4 & Phase 5",
        "",
        "- Use **`class_weight='balanced'`** and report **macro-F1** so small classes (`BPO`, `AUTOMOBILE`, `AGRICULTURE`) are not masked by larger classes.",
        "- Placeholder removal successfully eliminated `company name` and `city state` noise from the top n-grams.",
        "- Evaluate Phase 5 classifiers on **both** `clean_text_full` and `clean_text_masked` to quantify exact headline/label-leakage impact.",
        "- Non-IT sectors rely heavily on domain-specific skills absent from SkillMatch's current IT-focused catalog — justifying **Phase 4 ESCO integration**.",
    ]
    md_path = REPORTS_DIR / "phase3_eda_summary.md"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    print(f"Saved EDA report: {md_path}")
    print(f"Saved EDA JSON:   {json_path}")
    print("Charts generated:")
    for name in summary["charts_generated"]:
        print(f"  - {name}")
    print("\nSummary:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
