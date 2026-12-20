"""
Phase 1: Dataset Inspection Script for SkillMatch AI.

Inspects every CSV file in `dataset/`, reports schemas, row counts, missing values,
duplicates, data types, sample records, and key category distributions.
Saves a detailed report to `training/reports/phase1_dataset_analysis_report.md`
and `training/reports/phase1_dataset_summary.json`.
"""

import json
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASET_DIR = PROJECT_ROOT / "dataset"
REPORTS_DIR = PROJECT_ROOT / "training" / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def truncate_val(val, max_len: int = 80) -> str:
    if pd.isna(val):
        return "<NULL>"
    s = str(val).replace("\n", " ").replace("\r", " ")
    return s if len(s) <= max_len else s[: max_len - 3] + "..."


def inspect_all_files() -> dict:
    files = sorted(DATASET_DIR.glob("*.csv"))
    if not files:
        raise FileNotFoundError(f"No CSV files found in {DATASET_DIR}")

    summary = {"dataset_dir": str(DATASET_DIR), "file_count": len(files), "files": {}}
    md_lines = [
        "# Phase 1: Dataset Analysis Report — ESCO v1.0.8 (English CSV)",
        "",
        f"**Dataset Directory:** `{DATASET_DIR}`  ",
        f"**Total CSV Files:** {len(files)}",
        "",
        "## Executive Summary & Critical Finding",
        "",
        "This dataset is **ESCO v1.0.8** (*European Skills, Competences, Qualifications and Occupations*).",
        "It is a **structured occupational & skills taxonomy / ontology**, **NOT** a dataset of candidate resumes",
        "and **NOT** a dataset of labelled resume-to-job-description relevance pairs.",
        "",
        "### What You CAN and CANNOT Train Directly on This Dataset",
        "",
        "| ML Task | Directly Supported by ESCO v1.0.8? | Explanation |",
        "|---|---|---|",
        "| **Candidate Resume Classification** (raw resumes -> category) | **No** | No candidate resume documents are present in any file. |",
        "| **Supervised Resume-to-Job Matching** (resume + JD -> match score) | **No** | No resume-JD pairs or human relevance/hiring labels exist. |",
        "| **Skill/Competence -> Occupation/ISCO Group Classification** | **Yes** | `occupations_en.csv` + `occupationSkillRelations_en.csv` + `ISCOGroups_en.csv` map occupations, descriptions, and skills to ISCO hierarchy groups. |",
        "| **Skill Type / Reuse-Level Classification** | **Yes** | `skills_en.csv` has labelled `skillType` (knowledge vs skill/competence) and `reuseLevel` (transversal, sector-specific, occupation-specific, cross-sector). |",
        "| **Occupation <-> Skill Knowledge Graph & Skill Gap Recommender** | **Yes (huge upgrade!)** | 120k+ occupation-to-skill (`essential` / `optional`) links + skill-to-skill relations can dramatically expand SkillMatch's dictionary, synonyms, and role-to-skill matching! |",
        "",
        "## File Overview Table",
        "",
        "| File | Rows | Columns | Size (KB) | Duplicate Rows | Any Missing Values? |",
        "|---|---:|---:|---:|---:|---|",
    ]

    dfs = {}
    for fp in files:
        df = pd.read_csv(fp, low_memory=False)
        dfs[fp.name] = df
        size_kb = fp.stat().st_size / 1024
        dup_count = int(df.duplicated().sum())
        total_nulls = int(df.isna().sum().sum())
        null_flag = f"Yes ({total_nulls:,} cells)" if total_nulls > 0 else "No"

        md_lines.append(
            f"| `{fp.name}` | {len(df):,} | {len(df.columns)} | {size_kb:,.1f} | {dup_count:,} | {null_flag} |"
        )

        col_info = {}
        for col in df.columns:
            nulls = int(df[col].isna().sum())
            col_info[col] = {
                "dtype": str(df[col].dtype),
                "null_count": nulls,
                "null_pct": round(nulls / len(df) * 100, 2) if len(df) else 0.0,
                "unique_count": int(df[col].nunique(dropna=True)),
            }

        summary["files"][fp.name] = {
            "rows": int(len(df)),
            "columns": int(len(df.columns)),
            "size_bytes": int(fp.stat().st_size),
            "duplicate_rows": dup_count,
            "total_null_cells": total_nulls,
            "column_details": col_info,
        }

    # Detailed breakdown of key tables
    key_insights = {}

    if "occupations_en.csv" in dfs:
        occ = dfs["occupations_en.csv"]
        occ["isco_major"] = occ["iscoGroup"].astype(str).str.zfill(4).str[0]
        major_counts = occ["isco_major"].value_counts().sort_index().to_dict()
        key_insights["occupations_count"] = int(len(occ))
        key_insights["unique_isco_groups_in_occupations"] = int(occ["iscoGroup"].nunique())
        key_insights["isco_major_group_counts"] = {str(k): int(v) for k, v in major_counts.items()}

    if "skills_en.csv" in dfs:
        sk = dfs["skills_en.csv"]
        key_insights["skills_count"] = int(len(sk))
        key_insights["skill_type_distribution"] = {str(k): int(v) for k, v in sk["skillType"].value_counts(dropna=False).to_dict().items()}
        key_insights["reuse_level_distribution"] = {str(k): int(v) for k, v in sk["reuseLevel"].value_counts(dropna=False).to_dict().items()}

    if "occupationSkillRelations_en.csv" in dfs:
        osr = dfs["occupationSkillRelations_en.csv"]
        key_insights["occupation_skill_relations_count"] = int(len(osr))
        key_insights["relation_type_distribution"] = {str(k): int(v) for k, v in osr["relationType"].value_counts(dropna=False).to_dict().items()}
        key_insights["unique_occupations_in_relations"] = int(osr["occupationUri"].nunique())
        key_insights["unique_skills_in_relations"] = int(osr["skillUri"].nunique())
        key_insights["osr_skill_type_distribution"] = {str(k): int(v) for k, v in osr["skillType"].value_counts(dropna=False).to_dict().items()}

    if "skillSkillRelations_en.csv" in dfs:
        ssr = dfs["skillSkillRelations_en.csv"]
        key_insights["skill_skill_relations_count"] = int(len(ssr))
        key_insights["ssr_relation_type_distribution"] = {str(k): int(v) for k, v in ssr["relationType"].value_counts(dropna=False).to_dict().items()}

    if "ISCOGroups_en.csv" in dfs:
        isco = dfs["ISCOGroups_en.csv"]
        major_names = {}
        for _, row in isco.iterrows():
            code = str(row["code"])
            if len(code) == 1:
                major_names[code] = str(row["preferredLabel"])
        key_insights["isco_major_group_names"] = major_names

    if "ictSkillsCollection_en.csv" in dfs:
        key_insights["ict_skills_count"] = int(len(dfs["ictSkillsCollection_en.csv"]))
    if "languageSkillsCollection_en.csv" in dfs:
        key_insights["language_skills_count"] = int(len(dfs["languageSkillsCollection_en.csv"]))
    if "transversalSkillsCollection_en.csv" in dfs:
        key_insights["transversal_skills_count"] = int(len(dfs["transversalSkillsCollection_en.csv"]))

    # Check how many IT / Software occupations exist (e.g. ISCO code starting with 25 or 35)
    if "occupations_en.csv" in dfs:
        occ = dfs["occupations_en.csv"]
        codes = occ["iscoGroup"].astype(str)
        it_prof = occ[codes.str.startswith("25")]
        it_tech = occ[codes.str.startswith("35")]
        key_insights["it_professional_occupations_isco_25"] = int(len(it_prof))
        key_insights["it_technician_occupations_isco_35"] = int(len(it_tech))
        key_insights["sample_it_occupations"] = list(it_prof["preferredLabel"].head(12))

    # Check altLabels coverage in skills_en.csv (synonyms!)
    if "skills_en.csv" in dfs:
        sk = dfs["skills_en.csv"]
        has_alt = int(sk["altLabels"].notna().sum())
        key_insights["skills_with_alt_labels"] = has_alt

    summary["key_insights"] = key_insights

    # Append detailed per-file sections to Markdown report
    md_lines.extend([
        "",
        "## Key Quantitative Findings",
        "",
        f"- **Occupations (`occupations_en.csv`):** {key_insights.get('occupations_count', 0):,} unique occupations across {key_insights.get('unique_isco_groups_in_occupations', 0)} ISCO groups.",
        f"- **IT Professionals (ISCO 25xx):** {key_insights.get('it_professional_occupations_isco_25', 0)} occupations; **IT Technicians (ISCO 35xx):** {key_insights.get('it_technician_occupations_isco_35', 0)} occupations.",
        f"- **Skills & Knowledge (`skills_en.csv`):** {key_insights.get('skills_count', 0):,} entries ({key_insights.get('skills_with_alt_labels', 0):,} have synonym `altLabels`).",
        f"- **Occupation-to-Skill Relations (`occupationSkillRelations_en.csv`):** {key_insights.get('occupation_skill_relations_count', 0):,} links.",
        f"- **Skill-to-Skill Relations (`skillSkillRelations_en.csv`):** {key_insights.get('skill_skill_relations_count', 0):,} links.",
        f"- **Collections:** ICT={key_insights.get('ict_skills_count', 0)}, Languages={key_insights.get('language_skills_count', 0)}, Transversal={key_insights.get('transversal_skills_count', 0)}.",
        "",
        "### Occupation Distribution by ISCO Major Group (1-digit)",
        "",
        "| Major Code | Major Group Name | Occupation Count |",
        "|---|---|---:|",
    ])
    major_names = key_insights.get("isco_major_group_names", {})
    for code, cnt in key_insights.get("isco_major_group_counts", {}).items():
        md_lines.append(f"| `{code}` | {major_names.get(code, 'Unknown')} | {cnt:,} |")

    md_lines.extend([
        "",
        "### Skill Type & Reuse Level Distributions (`skills_en.csv`)",
        "",
        f"- **skillType:** `{json.dumps(key_insights.get('skill_type_distribution', {}))}`",
        f"- **reuseLevel:** `{json.dumps(key_insights.get('reuse_level_distribution', {}))}`",
        "",
        "### Occupation-Skill Relation Distribution (`occupationSkillRelations_en.csv`)",
        "",
        f"- **relationType:** `{json.dumps(key_insights.get('relation_type_distribution', {}))}`",
        f"- **skillType:** `{json.dumps(key_insights.get('osr_skill_type_distribution', {}))}`",
        "",
        "## Per-File Column Schemas & Missing Values",
        "",
    ])

    for name, df in dfs.items():
        md_lines.append(f"### `{name}` ({len(df):,} rows × {len(df.columns)} cols)")
        md_lines.append("")
        md_lines.append("| Column | Dtype | Missing | Missing % | Unique Values |")
        md_lines.append("|---|---|---:|---:|---:|")
        for col, info in summary["files"][name]["column_details"].items():
            md_lines.append(
                f"| `{col}` | `{info['dtype']}` | {info['null_count']:,} | {info['null_pct']}% | {info['unique_count']:,} |"
            )
        md_lines.append("")
        # Add 2 compact sample rows
        md_lines.append("**Sample rows (first 2):**")
        md_lines.append("")
        sample = df.head(2)
        for i, row in sample.iterrows():
            kv = ", ".join(f"`{c}`={truncate_val(row[c], 55)}" for c in df.columns[:6])
            extra = f" *(+{len(df.columns)-6} more cols)*" if len(df.columns) > 6 else ""
            md_lines.append(f"- Row {i}: {kv}{extra}")
        md_lines.append("")

    report_path = REPORTS_DIR / "phase1_dataset_analysis_report.md"
    json_path = REPORTS_DIR / "phase1_dataset_summary.json"
    report_path.write_text("\n".join(md_lines), encoding="utf-8")
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"Saved report: {report_path}")
    print(f"Saved JSON:   {json_path}")
    print("\n--- KEY INSIGHTS ---")
    print(json.dumps(key_insights, indent=2))
    print("\n--- FILE SUMMARY ---")
    for fname, info in summary["files"].items():
        print(
            f"{fname:38s} | rows={info['rows']:>7,d} | cols={info['columns']:>2d} | "
            f"dups={info['duplicate_rows']:>4d} | nulls={info['total_null_cells']:>6,d}"
        )
    return summary


if __name__ == "__main__":
    inspect_all_files()
