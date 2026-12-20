"""
Phase 1 READ-ONLY Dataset Inspection for Kaggle Resume Dataset (Resume.csv) + ESCO compatibility.

Strictly read-only: NEVER modifies, moves, deletes, or overwrites any dataset or app file.
Outputs inspection summary to training/reports/phase1_resume_inspection_report.md
and training/reports/phase1_resume_inspection_summary.json.
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASET_DIR = PROJECT_ROOT / "dataset"
ARCHIVE_DIR = DATASET_DIR / "archive (6)"
RESUME_CSV = ARCHIVE_DIR / "Resume" / "Resume.csv"
PDF_ROOT = ARCHIVE_DIR / "data" / "data"
ESCO_OCC = DATASET_DIR / "occupations_en.csv"
ESCO_SKILLS = DATASET_DIR / "skills_en.csv"
ESCO_ISCO = DATASET_DIR / "ISCOGroups_en.csv"
REPORTS_DIR = PROJECT_ROOT / "training" / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def snippet(val, max_len: int = 160) -> str:
    if pd.isna(val):
        return "<NULL>"
    s = re.sub(r"\s+", " ", str(val)).strip()
    return s if len(s) <= max_len else s[: max_len - 3] + "..."


def main():
    # 1. File discovery (read-only)
    csv_files = sorted(DATASET_DIR.rglob("*.csv"))
    zip_files = sorted(DATASET_DIR.rglob("*.zip"))
    pdf_files = sorted(PDF_ROOT.rglob("*.pdf")) if PDF_ROOT.exists() else []
    pdf_by_cat = {}
    if PDF_ROOT.exists():
        for cat_dir in sorted(d for d in PDF_ROOT.iterdir() if d.is_dir()):
            pdf_by_cat[cat_dir.name] = len(list(cat_dir.glob("*.pdf")))

    print(f"Found {len(csv_files)} CSV files, {len(zip_files)} ZIP files, {len(pdf_files)} PDF resumes.")

    if not RESUME_CSV.exists():
        raise FileNotFoundError(f"Expected Resume.csv not found at {RESUME_CSV}")

    # Load Resume.csv WITHOUT modifying anything
    df = pd.read_csv(RESUME_CSV, dtype={"ID": str})
    n_rows, n_cols = df.shape
    dtypes = {c: str(df[c].dtype) for c in df.columns}
    print(f"Resume.csv shape: {n_rows} rows x {n_cols} cols | columns: {list(df.columns)}")

    # 2. Data quality
    null_counts = {c: int(df[c].isna().sum()) for c in df.columns}
    exact_dup_rows = int(df.duplicated().sum())
    dup_ids = int(df["ID"].duplicated().sum()) if "ID" in df.columns else 0

    text_col = "Resume_str" if "Resume_str" in df.columns else df.columns[1]
    html_col = "Resume_html" if "Resume_html" in df.columns else None
    cat_col = "Category" if "Category" in df.columns else df.columns[-1]

    raw_texts = df[text_col].fillna("").astype(str)
    empty_text = int((raw_texts.str.strip() == "").sum())
    norm_texts = raw_texts.str.lower().str.replace(r"\s+", " ", regex=True).str.strip()

    exact_dup_text = int(raw_texts.duplicated().sum())
    norm_dup_text = int(norm_texts.duplicated().sum())

    # Duplicate texts with DIFFERENT category labels
    grp = (
        pd.DataFrame({"norm": norm_texts, "cat": df[cat_col].astype(str), "id": df["ID"].astype(str)})
        .groupby("norm")
        .agg(count=("cat", "size"), n_cats=("cat", "nunique"), cats=("cat", lambda s: sorted(set(s))), ids=("id", list))
    )
    dup_groups = grp[grp["count"] > 1]
    cross_cat_dups = dup_groups[dup_groups["n_cats"] > 1]
    same_cat_dup_groups = dup_groups[dup_groups["n_cats"] == 1]

    # Lengths
    char_lens = raw_texts.str.len()
    word_lens = raw_texts.apply(lambda s: len(s.split()))
    short_lt_100w = df.loc[word_lens < 100, ["ID", cat_col]].assign(words=word_lens[word_lens < 100]).to_dict("records")
    short_lt_50w = int((word_lens < 50).sum())
    long_gt_2000w = int((word_lens > 2000).sum())
    long_gt_3000w = int((word_lens > 3000).sum())

    # HTML tags & entities & special chars / encoding issues
    html_tag_pat = re.compile(r"<[a-zA-Z][^>]*>")
    html_entity_pat = re.compile(r"&(?:amp|lt|gt|quot|nbsp|#\d+);")
    str_with_html_tags = int(raw_texts.apply(lambda s: bool(html_tag_pat.search(s))).sum())
    str_with_html_entities = int(raw_texts.apply(lambda s: bool(html_entity_pat.search(s))).sum())
    html_col_with_tags = int(df[html_col].fillna("").astype(str).apply(lambda s: bool(html_tag_pat.search(s))).sum()) if html_col else 0

    replacement_char_rows = int(raw_texts.apply(lambda s: "\ufffd" in s).sum())
    non_ascii_rows = int(raw_texts.apply(lambda s: any(ord(ch) > 127 for ch in s)).sum())
    mojibake_pat = re.compile(r"(?:â€™|â€œ|â€|â€“|â€”|Ã©|Ã¢|Â )")
    mojibake_rows = int(raw_texts.apply(lambda s: bool(mojibake_pat.search(s))).sum())

    # 3. Category analysis
    cat_counts = df[cat_col].value_counts()
    cat_pcts = (cat_counts / n_rows * 100).round(2)
    n_cats = int(cat_counts.nunique()) if False else int(len(cat_counts))
    min_cat_cnt = int(cat_counts.min())
    max_cat_cnt = int(cat_counts.max())
    imbalance_ratio = round(max_cat_cnt / min_cat_cnt, 2) if min_cat_cnt > 0 else None
    cats_lt_50 = cat_counts[cat_counts < 50].to_dict()
    cats_lt_100 = cat_counts[cat_counts < 100].to_dict()

    # Check PDF vs CSV category alignment
    csv_cat_set = set(cat_counts.index)
    pdf_cat_set = set(pdf_by_cat.keys())
    pdf_alignment = {
        "total_pdfs": len(pdf_files),
        "categories_in_pdf_only": sorted(pdf_cat_set - csv_cat_set),
        "categories_in_csv_only": sorted(csv_cat_set - pdf_cat_set),
        "counts_match_all": all(pdf_by_cat.get(c, -1) == int(cat_counts[c]) for c in csv_cat_set),
        "mismatched_counts": {
            c: {"csv": int(cat_counts[c]), "pdf": pdf_by_cat.get(c, 0)}
            for c in sorted(csv_cat_set)
            if pdf_by_cat.get(c, 0) != int(cat_counts[c])
        },
    }

    # 4. Resume text & vocabulary analysis
    cv_uni = CountVectorizer(stop_words="english", token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9+#.\-]{1,}\b")
    X_uni = cv_uni.fit_transform(raw_texts)
    vocab_size = int(len(cv_uni.vocabulary_))
    uni_sums = np.asarray(X_uni.sum(axis=0)).ravel()
    uni_names = cv_uni.get_feature_names_out()
    top_unigrams = [
        {"term": str(uni_names[i]), "count": int(uni_sums[i])}
        for i in np.argsort(uni_sums)[::-1][:25]
    ]

    cv_bi = CountVectorizer(
        stop_words="english",
        ngram_range=(2, 2),
        min_df=10,
        token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9+#.\-]{1,}\b",
    )
    X_bi = cv_bi.fit_transform(raw_texts)
    bi_sums = np.asarray(X_bi.sum(axis=0)).ravel()
    bi_names = cv_bi.get_feature_names_out()
    top_bigrams = [
        {"term": str(bi_names[i]), "count": int(bi_sums[i])}
        for i in np.argsort(bi_sums)[::-1][:20]
    ]

    # Check tech / SkillMatch catalog skill presence (read-only import!)
    sys.path.insert(0, str(PROJECT_ROOT / "backend"))
    from app.utils.skill_extractor import extract_skills  # noqa: E402

    skill_doc_counts = Counter()
    skills_per_resume = []
    # Check across all 2,484 resumes (fast regex pass)
    for txt in raw_texts:
        found = extract_skills(txt)
        skills_per_resume.append(len(found))
        for s in found:
            skill_doc_counts[s["name"]] += 1

    top_catalog_skills = [{"skill": k, "resumes": int(v)} for k, v in skill_doc_counts.most_common(25)]
    resumes_with_zero_skills = int(sum(1 for c in skills_per_resume if c == 0))

    # Also check common hard-to-tokenize technical terms directly
    special_terms = ["C++", "C#", ".NET", "SQL", "Python", "Java", "JavaScript", "AWS", "Azure", "Docker", "Excel", "SAP", "HTML", "CSS", "PHP"]
    special_term_counts = {}
    for term in special_terms:
        pat = re.compile(rf"(?<![A-Za-z0-9_+#]){re.escape(term)}(?![A-Za-z0-9_+#])", re.IGNORECASE)
        special_term_counts[term] = int(sum(1 for t in raw_texts if pat.search(t)))

    # 5. Data leakage investigation
    # 5a. Near-duplicate pairs via TF-IDF cosine similarity >= 0.90 (exclude self-matches)
    tfidf = TfidfVectorizer(stop_words="english", max_features=10000, sublinear_tf=True)
    X_tf = tfidf.fit_transform(raw_texts)
    # Process in chunks to keep memory small
    chunk_size = 400
    near_dups_095 = 0
    near_dups_090 = 0
    cross_cat_near_090 = 0
    near_dup_examples = []
    cats_arr = df[cat_col].astype(str).to_numpy()
    ids_arr = df["ID"].astype(str).to_numpy()

    for start in range(0, n_rows, chunk_size):
        end = min(start + chunk_size, n_rows)
        sims = linear_kernel(X_tf[start:end], X_tf)
        for i_local in range(end - start):
            i = start + i_local
            row_sims = sims[i_local]
            # Only upper triangle j > i
            js = np.where(row_sims[i + 1 :] >= 0.90)[0] + (i + 1)
            for j in js:
                sc = float(row_sims[j])
                near_dups_090 += 1
                if sc >= 0.95:
                    near_dups_095 += 1
                if cats_arr[i] != cats_arr[j]:
                    cross_cat_near_090 += 1
                if len(near_dup_examples) < 10:
                    near_dup_examples.append({
                        "id_a": ids_arr[i],
                        "cat_a": cats_arr[i],
                        "id_b": ids_arr[j],
                        "cat_b": cats_arr[j],
                        "cosine_sim": round(sc, 4),
                    })

    # 5b. Category name leakage inside Resume_str (full text & first 120 chars / headline!)
    cat_leakage = {}
    total_exact_in_text = 0
    total_exact_in_header = 0
    for cat_name in sorted(cat_counts.index):
        sub = df.loc[df[cat_col] == cat_name, text_col].fillna("").astype(str)
        # Convert e.g. "BUSINESS-DEVELOPMENT" -> phrase "business development"
        phrase = cat_name.replace("-", " ").replace("_", " ").lower()
        pat = re.compile(rf"\b{re.escape(phrase)}\b", re.IGNORECASE)
        in_full = int(sub.apply(lambda s: bool(pat.search(s))).sum())
        in_head = int(sub.apply(lambda s: bool(pat.search(s[:120]))).sum())
        total_exact_in_text += in_full
        total_exact_in_header += in_head
        cat_leakage[cat_name] = {
            "total": int(len(sub)),
            "in_full_text": in_full,
            "in_full_pct": round(in_full / len(sub) * 100, 1),
            "in_first_120_chars": in_head,
            "in_header_pct": round(in_head / len(sub) * 100, 1),
        }

    # Check if Resume_str starts with job-title lines directly (typical of LiveCareer scraped resumes)
    header_samples = [snippet(df.loc[i, text_col], 100) for i in range(0, n_rows, max(1, n_rows // 10))][:10]

    # 6. ESCO Compatibility (read-only)
    esco_compat = {}
    if ESCO_OCC.exists() and ESCO_SKILLS.exists():
        occ_df = pd.read_csv(ESCO_OCC, low_memory=False)
        sk_df = pd.read_csv(ESCO_SKILLS, low_memory=False)
        occ_labels = set(occ_df["preferredLabel"].dropna().str.lower().str.strip())
        # Collect altLabels too
        occ_alts = set()
        for val in occ_df["altLabels"].dropna():
            for line in str(val).split("\n"):
                if line.strip():
                    occ_alts.add(line.strip().lower())

        direct_occ_matches = {}
        partial_occ_matches = {}
        for cat_name in sorted(cat_counts.index):
            phrase = cat_name.replace("-", " ").lower()
            if phrase in occ_labels:
                direct_occ_matches[cat_name] = f"exact preferredLabel: '{phrase}'"
            elif phrase in occ_alts:
                direct_occ_matches[cat_name] = f"exact altLabel: '{phrase}'"
            else:
                hits = [
                    str(lbl)
                    for lbl in occ_df["preferredLabel"].dropna().unique()
                    if phrase in str(lbl).lower()
                ][:5]
                partial_occ_matches[cat_name] = hits

        # Check sample ESCO skill preferredLabel overlap inside the resume corpus (first 500 resumes for speed? No, build fast token/phrase check on IT+common subset)
        # Check exact ESCO skills <= 3 words with len >= 4 that appear in concatenated lowercase sample (first 500 resumes)
        # Better: sample ALL 2,484 resumes by building a regex only for a representative ICT/skills probe? Let's do exact substring check for ESCO skill labels length >= 6 on 300 stratified resumes!
        sample_df = df.groupby(cat_col, group_keys=False).apply(
            lambda g: g.sample(min(len(g), 10), random_state=42), include_groups=False
        )
        sample_blob = " \n ".join(sample_df[text_col].fillna("").astype(str).str.lower().tolist())
        # Test only multi-char exact ESCO preferred labels (word-boundary sampled)
        esco_skill_labels = [str(s).strip().lower() for s in sk_df["preferredLabel"].dropna().unique() if len(str(s).strip()) >= 5]
        matched_esco_skills = 0
        matched_examples = []
        # Fast pre-filter with plain substring before word-boundary confirm
        for lbl in esco_skill_labels:
            if lbl in sample_blob:
                if re.search(rf"(?<![a-z0-9]){re.escape(lbl)}(?![a-z0-9])", sample_blob):
                    matched_esco_skills += 1
                    if len(matched_examples) < 25:
                        matched_examples.append(lbl)

        esco_compat = {
            "esco_occupations_total": int(len(occ_df)),
            "esco_skills_total": int(len(sk_df)),
            "direct_category_matches_count": len(direct_occ_matches),
            "direct_category_matches": direct_occ_matches,
            "partial_or_unmatched_categories": partial_occ_matches,
            "sample_resumes_checked_for_esco_skills": int(len(sample_df)),
            "esco_preferred_labels_len5plus_checked": len(esco_skill_labels),
            "esco_preferred_labels_matched_in_sample": matched_esco_skills,
            "matched_esco_skill_examples": matched_examples,
        }

    # Representative sample records (8 rows across diverse categories)
    sample_indices = np.linspace(0, n_rows - 1, 8, dtype=int).tolist()
    rep_records = []
    for idx in sample_indices:
        row = df.iloc[idx]
        rep_records.append({
            "row_index": int(idx),
            "ID": str(row.get("ID", "")),
            "Category": str(row.get(cat_col, "")),
            "Resume_str_len_chars": int(len(str(row.get(text_col, "")))),
            "Resume_str_len_words": int(len(str(row.get(text_col, "")).split())),
            "Resume_str_preview": snippet(row.get(text_col, ""), 160),
            "Resume_html_present": bool(html_col and pd.notna(row.get(html_col))),
        })

    # Length percentiles
    len_stats = {
        "char_min": int(char_lens.min()),
        "char_p5": int(np.percentile(char_lens, 5)),
        "char_median": int(char_lens.median()),
        "char_mean": round(float(char_lens.mean()), 1),
        "char_p95": int(np.percentile(char_lens, 95)),
        "char_max": int(char_lens.max()),
        "word_min": int(word_lens.min()),
        "word_p5": int(np.percentile(word_lens, 5)),
        "word_median": int(word_lens.median()),
        "word_mean": round(float(word_lens.mean()), 1),
        "word_p95": int(np.percentile(word_lens, 95)),
        "word_max": int(word_lens.max()),
    }

    summary = {
        "files_found": {
            "csv_count": len(csv_files),
            "zip_files": [str(z.relative_to(DATASET_DIR)) for z in zip_files],
            "top_level_csvs": [str(c.relative_to(DATASET_DIR)) for c in csv_files if c.parent == DATASET_DIR],
            "nested_csvs": [str(c.relative_to(DATASET_DIR)) for c in csv_files if c.parent != DATASET_DIR],
            "pdf_count": len(pdf_files),
            "pdf_alignment": pdf_alignment,
        },
        "resume_csv_overview": {
            "path": str(RESUME_CSV),
            "size_mb": round(RESUME_CSV.stat().st_size / (1024 * 1024), 2),
            "rows": n_rows,
            "columns": n_cols,
            "column_names": list(df.columns),
            "dtypes": dtypes,
        },
        "representative_records": rep_records,
        "data_quality": {
            "null_counts": null_counts,
            "exact_duplicate_rows": exact_dup_rows,
            "duplicate_ids": dup_ids,
            "empty_resume_texts": empty_text,
            "exact_duplicate_resume_str": exact_dup_text,
            "normalized_duplicate_resume_str": norm_dup_text,
            "same_category_duplicate_groups": int(len(same_cat_dup_groups)),
            "cross_category_duplicate_groups": int(len(cross_cat_dups)),
            "cross_category_duplicate_details": [
                {"cats": r["cats"], "ids": r["ids"], "count": int(r["count"])}
                for _, r in cross_cat_dups.head(10).iterrows()
            ],
            "short_resumes_lt_50_words": short_lt_50w,
            "short_resumes_lt_100_words_count": len(short_lt_100w),
            "short_resumes_lt_100_words_samples": short_lt_100w[:10],
            "long_resumes_gt_2000_words": long_gt_2000w,
            "long_resumes_gt_3000_words": long_gt_3000w,
            "resume_str_with_html_tags": str_with_html_tags,
            "resume_str_with_html_entities": str_with_html_entities,
            "resume_html_with_tags": html_col_with_tags,
            "replacement_char_rows": replacement_char_rows,
            "non_ascii_rows": non_ascii_rows,
            "mojibake_rows": mojibake_rows,
        },
        "categories": {
            "count": n_cats,
            "min_count": min_cat_cnt,
            "max_count": max_cat_cnt,
            "imbalance_ratio": imbalance_ratio,
            "lt_50_samples": cats_lt_50,
            "lt_100_samples": cats_lt_100,
            "distribution": [
                {"category": str(c), "count": int(cat_counts[c]), "pct": float(cat_pcts[c])}
                for c in cat_counts.index
            ],
        },
        "text_analysis": {
            "length_stats": len_stats,
            "vocabulary_size": vocab_size,
            "top_unigrams": top_unigrams,
            "top_bigrams": top_bigrams,
            "skillmatch_catalog_avg_skills_per_resume": round(float(np.mean(skills_per_resume)), 2),
            "skillmatch_catalog_median_skills_per_resume": float(np.median(skills_per_resume)),
            "resumes_with_zero_catalog_skills": resumes_with_zero_skills,
            "top_catalog_skills": top_catalog_skills,
            "special_term_resume_counts": special_term_counts,
        },
        "leakage_investigation": {
            "near_duplicate_pairs_cos_ge_0_90": near_dups_090,
            "near_duplicate_pairs_cos_ge_0_95": near_dups_095,
            "cross_category_near_dups_cos_ge_0_90": cross_cat_near_090,
            "near_duplicate_examples": near_dup_examples,
            "category_name_in_full_text_total": total_exact_in_text,
            "category_name_in_full_text_pct": round(total_exact_in_text / n_rows * 100, 1),
            "category_name_in_first_120_chars_total": total_exact_in_header,
            "category_name_in_first_120_chars_pct": round(total_exact_in_header / n_rows * 100, 1),
            "per_category_leakage": cat_leakage,
            "header_samples": header_samples,
        },
        "esco_compatibility": esco_compat,
    }

    json_path = REPORTS_DIR / "phase1_resume_inspection_summary.json"
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Build Markdown Report
    md = [
        "# Phase 1 Inspection Report: Kaggle Resume Dataset (`Resume.csv`) + ESCO Compatibility",
        "",
        "**Status:** Read-only inspection complete. No models trained, no original files modified.",
        "",
        "## 1. Dataset Overview",
        "",
        f"- **Main file:** `dataset/archive (6)/Resume/Resume.csv` ({summary['resume_csv_overview']['size_mb']} MB)",
        f"- **Companion PDFs:** {len(pdf_files):,} PDF files under `dataset/archive (6)/data/data/<CATEGORY>/` (counts match CSV across all categories: **{pdf_alignment['counts_match_all']}**)",
        f"- **ZIP archives inside `dataset/`:** `{', '.join(summary['files_found']['zip_files'])}`",
        f"- **ESCO v1.0.8 CSVs present at `dataset/` root:** {len(summary['files_found']['top_level_csvs'])} files",
        f"- **Rows × Columns:** **{n_rows:,} rows × {n_cols} columns**",
        f"- **Columns & dtypes:** {', '.join(f'`{c}` (`{t}`)' for c, t in dtypes.items())}",
        "",
        "### Representative Sample Records (8 diverse rows)",
        "",
        "| Row | ID | Category | Words | `Resume_str` Preview |",
        "|---:|---|---|---:|---|",
    ]
    for rec in rep_records:
        md.append(
            f"| {rec['row_index']} | `{rec['ID']}` | `{rec['Category']}` | {rec['Resume_str_len_words']} | {rec['Resume_str_preview']} |"
        )

    md.extend([
        "",
        "## 2. Data Quality Report",
        "",
        "| Check | Count | Notes |",
        "|---|---:|---|",
        f"| Null / missing cells | {sum(null_counts.values())} | Per col: `{json.dumps(null_counts)}` |",
        f"| Empty/blank `Resume_str` | {empty_text} | — |",
        f"| Exact duplicate full rows | {exact_dup_rows} | — |",
        f"| Duplicate `ID` values | {dup_ids} | — |",
        f"| Exact duplicate `Resume_str` | {exact_dup_text} | — |",
        f"| Whitespace/case-normalized duplicate `Resume_str` | {norm_dup_text} | {len(same_cat_dup_groups)} same-category group(s), **{len(cross_cat_dups)} cross-category group(s)** |",
        f"| Short resumes (< 50 words) | {short_lt_50w} | < 100 words: {len(short_lt_100w)} |",
        f"| Very long resumes (> 2,000 words) | {long_gt_2000w} | > 3,000 words: {long_gt_3000w} |",
        f"| HTML tags in `Resume_str` | {str_with_html_tags} | `Resume_html` with tags: {html_col_with_tags:,} / {n_rows:,} |",
        f"| HTML entities in `Resume_str` | {str_with_html_entities} | e.g., `&amp;`, `&nbsp;` |",
        f"| Non-ASCII characters (rows) | {non_ascii_rows:,} | Replacement char `\\ufffd`: {replacement_char_rows} · Mojibake patterns: {mojibake_rows} |",
        "",
        "## 3. Category Distribution",
        "",
        f"- **Total categories:** {n_cats}",
        f"- **Min / Max samples:** {min_cat_cnt} / {max_cat_cnt} (imbalance ratio: **{imbalance_ratio}×**)",
        f"- **Categories < 50 samples:** `{json.dumps(cats_lt_50)}`",
        f"- **Categories < 100 samples:** `{json.dumps(cats_lt_100)}`",
        "",
        "| Category | Count | Share (%) |",
        "|---|---:|---:|",
    ])
    for item in summary["categories"]["distribution"]:
        md.append(f"| `{item['category']}` | {item['count']} | {item['pct']:.2f}% |")

    md.extend([
        "",
        "## 4. Resume Text Analysis",
        "",
        f"- **Character length:** min `{len_stats['char_min']:,}`, p5 `{len_stats['char_p5']:,}`, median `{len_stats['char_median']:,}`, mean `{len_stats['char_mean']:,}`, p95 `{len_stats['char_p95']:,}`, max `{len_stats['char_max']:,}`",
        f"- **Word count:** min `{len_stats['word_min']:,}`, p5 `{len_stats['word_p5']:,}`, median `{len_stats['word_median']:,}`, mean `{len_stats['word_mean']:,}`, p95 `{len_stats['word_p95']:,}`, max `{len_stats['word_max']:,}`",
        f"- **Vocabulary size (unigrams, stop words removed):** **{vocab_size:,}** unique tokens",
        f"- **Existing SkillMatch catalog hits:** avg **{summary['text_analysis']['skillmatch_catalog_avg_skills_per_resume']}** skills/resume (median {summary['text_analysis']['skillmatch_catalog_median_skills_per_resume']}); **{resumes_with_zero_skills}** resumes had 0 catalog skill hits (highlights value of adding ESCO skills for non-IT sectors!).",
        f"- **Top unigrams:** {', '.join(f'`{t['term']}` ({t['count']:,})' for t in top_unigrams[:15])}",
        f"- **Top bigrams:** {', '.join(f'`{t['term']}` ({t['count']:,})' for t in top_bigrams[:12])}",
        f"- **Special technical term counts (resumes containing term):** `{json.dumps(special_term_counts)}`",
        "",
        "## 5. Data Leakage Investigation",
        "",
        f"- **Near-duplicate pairs (TF-IDF cosine ≥ 0.90):** **{near_dups_090}** pairs (**{near_dups_095}** ≥ 0.95; **{cross_cat_near_090}** across different categories!)",
        f"- **Exact category name appears in full `Resume_str`:** **{total_exact_in_text:,} / {n_rows:,} ({summary['leakage_investigation']['category_name_in_full_text_pct']}%)**",
        f"- **Exact category name appears in FIRST 120 chars (headline):** **{total_exact_in_header:,} / {n_rows:,} ({summary['leakage_investigation']['category_name_in_first_120_chars_pct']}%)**",
        "",
        "**Top headline-leakage categories (first 120 chars):**",
        "",
    ])
    top_leak = sorted(cat_leakage.items(), key=lambda kv: -kv[1]["in_header_pct"])[:10]
    for cat_n, info in top_leak:
        md.append(f"- `{cat_n}`: {info['in_first_120_chars']}/{info['total']} ({info['in_header_pct']}%) in first 120 chars; {info['in_full_text']}/{info['total']} ({info['in_full_pct']}%) in full text")

    md.extend([
        "",
        "## 6. ESCO Compatibility Analysis",
        "",
        f"- **Direct exact matches (category → ESCO occupation preferred/alt label):** **{esco_compat.get('direct_category_matches_count', 0)} / {n_cats}** categories",
        f"- **ESCO skill probe (stratified sample of {esco_compat.get('sample_resumes_checked_for_esco_skills', 0)} resumes):** **{esco_compat.get('esco_preferred_labels_matched_in_sample', 0):,}** of {esco_compat.get('esco_preferred_labels_len5plus_checked', 0):,} ESCO preferred skill labels (len ≥ 5) matched via word-boundary lookup.",
        f"- **Sample matched ESCO skills:** {', '.join(esco_compat.get('matched_esco_skill_examples', [])[:20])}",
        "",
        "**Direct ESCO category matches:**",
        "",
    ])
    for c, desc in esco_compat.get("direct_category_matches", {}).items():
        md.append(f"- `{c}` → {desc}")
    md.extend([
        "",
        "**Note:** Categories like `INFORMATION-TECHNOLOGY`, `HR`, `BPO`, `BUSINESS-DEVELOPMENT`, `DIGITAL-MEDIA`, `AUTOMOBILE`, `FINANCE`, `HEALTHCARE`, etc. are broad **sector/industry buckets**, NOT single ESCO occupations. They map better to **ISCO groups / multiple ESCO occupations** than 1-to-1 occupation titles.",
        "",
        "## 7. SkillMatch AI Compatibility Assessment",
        "",
        "| Functionality | Verdict | Why |",
        "|---|---|---|",
        "| **A. Resume classification** | **Suitable** (with leakage controls) | 2,484 real text resumes across 24 labelled categories; must deduplicate/group near-duplicates and test headline-masking so models learn real content rather than title leakage. |",
        "| **B. Resume skill extraction** | **Suitable** | Real full-length resumes across IT & non-IT domains containing rich skill, tool, and experience phrases; pairs very well with ESCO `skills_en.csv` + `altLabels`. |",
        "| **C. Occupation recommendation** | **Partially suitable** | Broad categories (`INFORMATION-TECHNOLOGY`, `ENGINEERING`) can anchor coarse domain routing and be mapped to clusters of ESCO occupations, but individual job titles must be extracted from resume text rather than taken directly from `Category`. |",
        "| **D. Resume-to-job-description matching** | **Not suitable** | Contains NO job descriptions and NO resume–JD relevance/fit labels. |",
        "| **E. Candidate-job relevance scoring** | **Not suitable** | Contains NO ground-truth match scores, recruiter decisions, or shortlist labels required to train or evaluate a supervised relevance scorer. |",
    ])

    report_path = REPORTS_DIR / "phase1_resume_inspection_report.md"
    report_path.write_text("\n".join(md), encoding="utf-8")

    print(f"Saved report: {report_path}")
    print(f"Saved JSON:   {json_path}")
    print("\n=== QUICK CONSOLE SUMMARY ===")
    print(f"Rows: {n_rows}, Cols: {n_cols}, Categories: {n_cats}, Imbalance: {imbalance_ratio}x")
    print(f"Nulls: {null_counts} | Empty: {empty_text} | Exact dup rows: {exact_dup_rows} | Norm dup Resume_str: {norm_dup_text}")
    print(f"Cross-cat exact dups: {len(cross_cat_dups)} | Near-dups >=0.90: {near_dups_090} | >=0.95: {near_dups_095} | Cross-cat near-dups: {cross_cat_near_090}")
    print(f"Short (<50w): {short_lt_50w} | (<100w): {len(short_lt_100w)} | Long (>2000w): {long_gt_2000w}")
    print(f"HTML tags in Resume_str: {str_with_html_tags} | entities: {str_with_html_entities} | non-ASCII rows: {non_ascii_rows} | mojibake: {mojibake_rows} | repl char: {replacement_char_rows}")
    print(f"Headline cat leakage (first 120 chars): {total_exact_in_header}/{n_rows} ({round(total_exact_in_header/n_rows*100,1)}%)")
    print(f"Full-text cat leakage: {total_exact_in_text}/{n_rows} ({round(total_exact_in_text/n_rows*100,1)}%)")
    print(f"Zero SkillMatch-catalog skills: {resumes_with_zero_skills}/{n_rows}")
    print(f"Direct ESCO category matches: {esco_compat.get('direct_category_matches_count', 0)}/{n_cats}")
    print(f"ESCO sample skill matches: {esco_compat.get('esco_preferred_labels_matched_in_sample', 0)} in {esco_compat.get('sample_resumes_checked_for_esco_skills', 0)} resumes")
    print(f"Categories < 100: {cats_lt_100}")
    print(f"PDF alignment counts_match_all: {pdf_alignment['counts_match_all']} | mismatches: {pdf_alignment['mismatched_counts']}")


if __name__ == "__main__":
    main()
