"""
Phase 2: Data Cleaning & Preprocessing for Kaggle Resume.csv (SkillMatch AI).

Reads ONLY from dataset/archive (6)/Resume/Resume.csv (read-only).
Never modifies, deletes, or overwrites original dataset files or app code.

Outputs saved to training/processed/:
  - resumes_cleaned.csv        (cleaned full + masked text, normalized category, dup_group_id)
  - near_duplicate_groups.json (clusters with TF-IDF cosine >= 0.95 for leakage-safe splitting)
  - preprocessing_summary.json (exact before/after counts and verification checks)
"""

import html
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESUME_CSV = PROJECT_ROOT / "dataset" / "archive (6)" / "Resume" / "Resume.csv"
PROCESSED_DIR = PROJECT_ROOT / "training" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

MIN_WORD_COUNT = 30
NEAR_DUP_THRESHOLD = 0.95

MOJIBAKE_MAP = {
    "â€™": "'",
    "â€˜": "'",
    "â€œ": '"',
    "â€\x9d": '"',
    "â€ ": '"',
    "â€“": "-",
    "â€”": "-",
    "â€¢": " ",
    "Ã©": "e",
    "Ã¨": "e",
    "Ã¡": "a",
    "Ã ": "a",
    "Ã³": "o",
    "Ã±": "n",
    "Â ": " ",
    "Â": " ",
}

# Category words/phrases to mask in clean_text_masked to control label leakage
CATEGORY_MASK_PATTERNS = {
    "ACCOUNTANT": [r"\baccountants?\b", r"\baccounting\b"],
    "ADVOCATE": [r"\badvocates?\b"],
    "AGRICULTURE": [r"\bagricultur(?:e|al)\b"],
    "APPAREL": [r"\bapparel\b"],
    "ARTS": [r"\barts?\b"],
    "AUTOMOBILE": [r"\bautomobiles?\b", r"\bautomotive\b"],
    "AVIATION": [r"\baviation\b"],
    "BANKING": [r"\bbanking\b"],
    "BPO": [r"\bbpo\b", r"\bbusiness\s+process\s+outsourcing\b"],
    "BUSINESS-DEVELOPMENT": [r"\bbusiness[\s\-]+development\b"],
    "CHEF": [r"\bchefs?\b"],
    "CONSTRUCTION": [r"\bconstruction\b"],
    "CONSULTANT": [r"\bconsultants?\b"],
    "DESIGNER": [r"\bdesigners?\b"],
    "DIGITAL-MEDIA": [r"\bdigital[\s\-]+media\b"],
    "ENGINEERING": [r"\bengineering\b", r"\bengineers?\b"],
    "FINANCE": [r"\bfinance\b", r"\bfinancial\b"],
    "FITNESS": [r"\bfitness\b"],
    "HEALTHCARE": [r"\bhealth[\s\-]*care\b"],
    "HR": [r"\bhr\b", r"\bhuman\s+resources?\b"],
    "INFORMATION-TECHNOLOGY": [r"\binformation[\s\-]+technology\b"],
    "PUBLIC-RELATIONS": [r"\bpublic[\s\-]+relations\b"],
    "SALES": [r"\bsales\b"],
    "TEACHER": [r"\bteachers?\b"],
}

# Redaction placeholders commonly present in this dataset
PLACEHOLDER_PATTERNS = [
    re.compile(r"\bcompany\s+name\b", re.IGNORECASE),
    re.compile(r"\bcity\s*,?\s*state\b", re.IGNORECASE),
    re.compile(r"\bstate\s*,\s*usa\b", re.IGNORECASE),
    re.compile(r"\bcurrent\s+company\b", re.IGNORECASE),
]

HTML_TAG_PAT = re.compile(r"<[^>]+>")
BULLET_PAT = re.compile(r"[•▪◦‣●■◆►▸➢➤❖★☆·\u2022\u2023\u25e6\u2043\u2219]+")
DECOR_PAT = re.compile(r"[=_~*]{2,}|-{3,}")
# Preserve letters, digits, whitespace, and tech-relevant punctuation: + # . - / & , : ; ( ) ' "
DISALLOWED_CHARS_PAT = re.compile(r"[^A-Za-z0-9\s+#.\-/&,:;()'\"%]")


def normalize_category(raw: str) -> str:
    """Normalize category label to clean uppercase hyphenated form."""
    s = str(raw).strip().upper()
    s = re.sub(r"[\s_]+", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s


def category_display_name(cat: str) -> str:
    return " ".join(
        part if part in {"HR", "BPO"} else part.title()
        for part in cat.split("-")
    )


def clean_resume_text(raw: str) -> str:
    """
    Clean encoding artifacts, HTML, placeholders, and decorative punctuation
    while preserving technical terms like C++, C#, .NET, ASP.NET, Node.js, SQL, Python.
    """
    if not isinstance(raw, str):
        return ""
    text = raw
    # Fix common mojibake sequences first
    for bad, good in MOJIBAKE_MAP.items():
        if bad in text:
            text = text.replace(bad, good)
    # Normalize HTML entities & strip any residual HTML tags
    text = html.unescape(text)
    text = HTML_TAG_PAT.sub(" ", text)
    # Unicode NFKC normalizes fullwidth hyphens (\uff0d -> -), smart quotes, etc.
    text = unicodedata.normalize("NFKC", text)
    # Replace unicode dashes and replacement chars
    text = text.replace("\ufffd", " ")
    text = re.sub(r"[\u2010-\u2015\u2212]", "-", text)
    text = text.replace("\u2018", "'").replace("\u2019", "'")
    text = text.replace("\u201c", '"').replace("\u201d", '"')
    # Replace bullet & decorative symbols with space
    text = BULLET_PAT.sub(" ", text)
    text = DECOR_PAT.sub(" ", text)
    # Remove redaction placeholders (Company Name, City , State)
    for pat in PLACEHOLDER_PATTERNS:
        text = pat.sub(" ", text)
    # Remove other irrelevant special chars while keeping +, #, ., -, / for tech tokens
    text = DISALLOWED_CHARS_PAT.sub(" ", text)
    # Normalize punctuation spacing & whitespace WITHOUT merging leading-dot tech tokens like .NET / .js
    text = re.sub(r"\s+([,.;:])(?=\s|$)", r"\1", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def mask_category_terms(text: str, category: str) -> str:
    """Mask exact category phrases to measure leakage-free resume classification."""
    patterns = CATEGORY_MASK_PATTERNS.get(category, [])
    masked = text
    for pat in patterns:
        masked = re.sub(pat, " ", masked, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", masked).strip()


def find_near_duplicate_clusters(texts: list[str], threshold: float = NEAR_DUP_THRESHOLD) -> tuple[list[int], dict]:
    """
    Cluster near-duplicate documents using connected components over TF-IDF cosine >= threshold.
    Returns (group_ids per row, cluster_info dict).
    """
    n = len(texts)
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    vec = TfidfVectorizer(stop_words="english", max_features=10000, sublinear_tf=True)
    X = vec.fit_transform(texts)
    chunk = 400
    pairs_found = 0
    for start in range(0, n, chunk):
        end = min(start + chunk, n)
        sims = linear_kernel(X[start:end], X)
        for i_local in range(end - start):
            i = start + i_local
            js = np.where(sims[i_local, i + 1 :] >= threshold)[0] + (i + 1)
            for j in js:
                union(i, int(j))
                pairs_found += 1

    clusters = defaultdict(list)
    for idx in range(n):
        clusters[find(idx)].append(idx)

    # Remap root IDs to clean sequential group IDs
    root_to_gid = {}
    group_ids = []
    for idx in range(n):
        root = find(idx)
        if root not in root_to_gid:
            root_to_gid[root] = len(root_to_gid)
        group_ids.append(root_to_gid[root])

    multi_clusters = {
        str(root_to_gid[root]): members
        for root, members in clusters.items()
        if len(members) > 1
    }
    return group_ids, {"pairs_at_threshold": pairs_found, "multi_member_clusters": multi_clusters}


def count_term(series: pd.Series, term: str) -> int:
    pat = re.compile(rf"(?<![A-Za-z0-9_+#]){re.escape(term)}(?![A-Za-z0-9_+#])", re.IGNORECASE)
    return int(series.apply(lambda s: bool(pat.search(s))).sum())


def main():
    if not RESUME_CSV.exists():
        raise FileNotFoundError(f"Resume.csv not found at {RESUME_CSV}")

    raw_df = pd.read_csv(RESUME_CSV, dtype={"ID": str})
    initial_rows = len(raw_df)
    print(f"Loaded raw Resume.csv: {initial_rows:,} rows x {raw_df.shape[1]} cols")

    # Preserve only relevant columns (do NOT keep Resume_html bloat in processed ML table)
    df = raw_df[["ID", "Resume_str", "Category"]].copy()
    df["raw_text"] = df["Resume_str"].fillna("").astype(str)
    df["category"] = df["Category"].apply(normalize_category)
    df["category_display"] = df["category"].apply(category_display_name)

    # Track technical terms BEFORE cleaning to verify preservation
    verify_terms = ["C++", "C#", ".NET", "SQL", "Python", "Java", "JavaScript", "AWS", "Azure", "Docker", "HTML", "CSS", "PHP", "SAP", "Excel"]
    before_term_counts = {t: count_term(df["raw_text"], t) for t in verify_terms}

    # Drop null / blank / ultra-short resumes
    df["raw_word_count"] = df["raw_text"].apply(lambda s: len(s.split()))
    short_mask = df["raw_word_count"] < MIN_WORD_COUNT
    dropped_short = df.loc[short_mask, ["ID", "category", "raw_word_count"]].to_dict("records")
    df = df.loc[~short_mask].copy()

    # Clean text
    df["clean_text_full"] = df["raw_text"].apply(clean_resume_text)
    df["clean_text_masked"] = [
        mask_category_terms(txt, cat) for txt, cat in zip(df["clean_text_full"], df["category"])
    ]

    # Check exact/normalized duplicates AFTER cleaning
    df["norm_key"] = df["clean_text_full"].str.lower()
    dup_mask = df["norm_key"].duplicated(keep="first")
    dropped_dups = df.loc[dup_mask, ["ID", "category"]].to_dict("records")
    df = df.loc[~dup_mask].copy().reset_index(drop=True)

    # Final safety filter on clean word count
    df["clean_word_count"] = df["clean_text_full"].apply(lambda s: len(s.split()))
    df["masked_word_count"] = df["clean_text_masked"].apply(lambda s: len(s.split()))
    df["clean_char_count"] = df["clean_text_full"].str.len()

    # Assign near-duplicate group IDs for leakage-free splitting in Phase 5
    group_ids, cluster_info = find_near_duplicate_clusters(df["clean_text_full"].tolist(), NEAR_DUP_THRESHOLD)
    df["dup_group_id"] = group_ids

    # Map multi-member clusters with IDs & categories for auditability
    cluster_audit = []
    for gid, member_idxs in cluster_info["multi_member_clusters"].items():
        cluster_audit.append({
            "dup_group_id": int(gid),
            "size": len(member_idxs),
            "records": [
                {"ID": str(df.loc[i, "ID"]), "category": str(df.loc[i, "category"])}
                for i in member_idxs
            ],
        })

    # Verify technical term preservation AFTER cleaning
    after_term_counts = {t: count_term(df["clean_text_full"], t) for t in verify_terms}
    repl_char_after = int(df["clean_text_full"].apply(lambda s: "\ufffd" in s).sum())
    html_tag_after = int(df["clean_text_full"].apply(lambda s: bool(HTML_TAG_PAT.search(s))).sum())

    # Save cleaned dataset
    out_cols = [
        "ID",
        "category",
        "category_display",
        "clean_text_full",
        "clean_text_masked",
        "raw_word_count",
        "clean_word_count",
        "masked_word_count",
        "clean_char_count",
        "dup_group_id",
    ]
    out_csv = PROCESSED_DIR / "resumes_cleaned.csv"
    df[out_cols].to_csv(out_csv, index=False, encoding="utf-8")

    # Save near-duplicate cluster metadata
    nd_path = PROCESSED_DIR / "near_duplicate_groups.json"
    nd_path.write_text(
        json.dumps(
            {
                "threshold": NEAR_DUP_THRESHOLD,
                "pairs_at_threshold": cluster_info["pairs_at_threshold"],
                "cluster_count": len(cluster_audit),
                "clusters": cluster_audit,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # Verify residual category leakage inside clean_text_masked
    masked_leak_hits = 0
    for txt, cat in zip(df["clean_text_masked"], df["category"]):
        phrase = cat.replace("-", " ").lower()
        if re.search(rf"\b{re.escape(phrase)}\b", txt, re.IGNORECASE):
            masked_leak_hits += 1

    summary = {
        "source_csv": str(RESUME_CSV),
        "output_csv": str(out_csv),
        "initial_rows": initial_rows,
        "dropped_short_or_empty": dropped_short,
        "dropped_exact_duplicates": dropped_dups,
        "final_rows": int(len(df)),
        "categories_count": int(df["category"].nunique()),
        "near_duplicate_threshold": NEAR_DUP_THRESHOLD,
        "near_duplicate_pairs_remaining": cluster_info["pairs_at_threshold"],
        "near_duplicate_clusters_remaining": len(cluster_audit),
        "replacement_chars_after_cleaning": repl_char_after,
        "html_tags_after_cleaning": html_tag_after,
        "exact_category_phrase_in_masked_text": masked_leak_hits,
        "avg_clean_word_count": round(float(df["clean_word_count"].mean()), 1),
        "median_clean_word_count": float(df["clean_word_count"].median()),
        "avg_masked_word_count": round(float(df["masked_word_count"].mean()), 1),
        "technical_term_counts_before": before_term_counts,
        "technical_term_counts_after": after_term_counts,
        "category_counts_after": {str(k): int(v) for k, v in df["category"].value_counts().to_dict().items()},
    }
    sum_path = PROCESSED_DIR / "preprocessing_summary.json"
    sum_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"Saved cleaned CSV: {out_csv} ({len(df):,} rows)")
    print(f"Saved clusters:    {nd_path} ({len(cluster_audit)} multi-member cluster(s))")
    print(f"Saved summary:     {sum_path}")
    print("\n=== PHASE 2 VERIFICATION ===")
    print(f"Initial rows: {initial_rows} | Dropped short/empty: {len(dropped_short)} | Dropped dups: {len(dropped_dups)} | Final: {len(df)}")
    print(f"Dropped short/empty details: {dropped_short}")
    print(f"Dropped dup details:         {dropped_dups}")
    print(f"Near-dup clusters (>= {NEAR_DUP_THRESHOLD}): {len(cluster_audit)} ({cluster_info['pairs_at_threshold']} pairs)")
    print(f"Replacement chars remaining: {repl_char_after} | HTML tags remaining: {html_tag_after}")
    print(f"Exact category phrases remaining in clean_text_masked: {masked_leak_hits}")
    print("Tech term preservation (before -> after):")
    for t in verify_terms:
        print(f"  {t:12s}: {before_term_counts[t]:>4d} -> {after_term_counts[t]:>4d}")


if __name__ == "__main__":
    main()
