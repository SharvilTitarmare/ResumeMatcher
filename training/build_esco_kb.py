"""
Phase 4: ESCO v1.0.8 Knowledge Base & Searchable Skill-Index Builder (SkillMatch AI).

Reads ONLY from dataset/*.csv (read-only).
Saves structured artifacts into `models/`:
  - models/esco_knowledge_base.json  (2,942 occupations + ISCO groups + essential/optional skill lists)
  - models/esco_skill_index.pkl      (fast searchable skill/synonym/relation index for runtime inference)
  - models/esco_category_mapping.json (defensible Resume.csv 24-category -> ESCO/ISCO mapping)

Saves summary report to `training/reports/phase4_esco_integration_report.md`.
"""

import json
import pickle
import re
from collections import defaultdict
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASET_DIR = PROJECT_ROOT / "dataset"
MODELS_DIR = PROJECT_ROOT / "models"
REPORTS_DIR = PROJECT_ROOT / "training" / "reports"
MODELS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# Defensible, transparent mapping of the 24 broad Resume.csv categories to ESCO ISCO prefixes.
# None are fabricated 1:1 occupations; mapping_type documents exactness honestly.
CATEGORY_TO_ESCO_ISCO = {
    "ACCOUNTANT": {"isco_prefixes": ["2411", "3313"], "mapping_type": "exact_and_isco_group", "note": "Matches ESCO 'accountant' (preferredLabel) and accounting professionals/associate professionals (ISCO 2411, 3313)."},
    "ADVOCATE": {"isco_prefixes": ["2611", "2619", "3411"], "mapping_type": "exact_and_isco_group", "note": "Matches ESCO altLabel 'advocate' and legal professionals (ISCO 2611, 2619, 3411)."},
    "AGRICULTURE": {"isco_prefixes": ["2132", "3142", "61"], "mapping_type": "isco_group_cluster", "note": "Broad sector bucket mapped to farming/agronomy professionals & skilled agricultural workers."},
    "APPAREL": {"isco_prefixes": ["2163", "753"], "mapping_type": "isco_group_cluster", "note": "Broad sector bucket mapped to garment/fashion designers and textile/apparel trade workers."},
    "ARTS": {"isco_prefixes": ["265", "216"], "mapping_type": "isco_group_cluster", "note": "Broad sector bucket mapped to creative/performing artists and visual/graphic designers."},
    "AUTOMOBILE": {"isco_prefixes": ["7231", "2144", "3115"], "mapping_type": "isco_group_cluster", "note": "Broad sector bucket mapped to motor vehicle mechanics/repairers and mechanical engineering."},
    "AVIATION": {"isco_prefixes": ["3153", "3154", "5111", "7232"], "mapping_type": "isco_group_cluster", "note": "Broad sector bucket mapped to pilots, air traffic controllers, cabin crew, and aircraft mechanics."},
    "BANKING": {"isco_prefixes": ["2412", "3312", "4211"], "mapping_type": "isco_group_cluster", "note": "Broad sector bucket mapped to financial advisers, credit/loan officers, and bank tellers."},
    "BPO": {"isco_prefixes": ["4222", "4223", "5244", "3343"], "mapping_type": "isco_group_cluster", "note": "Approximate cluster: contact center, customer support, and administrative outsourcing roles."},
    "BUSINESS-DEVELOPMENT": {"isco_prefixes": ["1221", "2431", "2432", "3322"], "mapping_type": "isco_group_cluster", "note": "Broad bucket mapped to sales/marketing managers and commercial/business development roles."},
    "CHEF": {"isco_prefixes": ["3434", "5120"], "mapping_type": "exact_and_isco_group", "note": "Matches ESCO 'chef' (preferredLabel) and cooks/culinary professionals (ISCO 3434, 5120)."},
    "CONSTRUCTION": {"isco_prefixes": ["1323", "2142", "3123", "711", "712"], "mapping_type": "isco_group_cluster", "note": "Broad sector bucket mapped to civil engineering, construction managers, and building trades."},
    "CONSULTANT": {"isco_prefixes": ["2421", "2413", "2511"], "mapping_type": "isco_group_cluster", "note": "Broad cross-domain bucket mapped primarily to management, organization, and systems analysts/consultants."},
    "DESIGNER": {"isco_prefixes": ["2163", "2166", "2161"], "mapping_type": "exact_and_isco_group", "note": "Matches ESCO altLabel 'designer' and product/graphic/interior/architectural design groups."},
    "DIGITAL-MEDIA": {"isco_prefixes": ["2166", "2431", "2432", "2642"], "mapping_type": "isco_group_cluster", "note": "Broad bucket mapped to multimedia/graphic designers, marketing, and digital communications roles."},
    "ENGINEERING": {"isco_prefixes": ["214", "215", "311"], "mapping_type": "isco_group_cluster", "note": "Broad sector bucket mapped to engineering professionals & engineering technicians (excluding software-only 25xx)."},
    "FINANCE": {"isco_prefixes": ["2411", "2412", "2413", "3311"], "mapping_type": "isco_group_cluster", "note": "Broad sector bucket mapped to finance managers, analysts, accountants, and securities dealers."},
    "FITNESS": {"isco_prefixes": ["3422", "3423"], "mapping_type": "isco_group_cluster", "note": "Mapped to sports coaches, fitness instructors, and recreation leaders."},
    "HEALTHCARE": {"isco_prefixes": ["22", "32"], "mapping_type": "isco_group_cluster", "note": "Broad sector bucket mapped to health professionals and health associate professionals."},
    "HR": {"isco_prefixes": ["1212", "2423", "4416"], "mapping_type": "isco_group_cluster", "note": "Mapped to human resource managers, HR/recruitment specialists, and personnel clerks."},
    "INFORMATION-TECHNOLOGY": {"isco_prefixes": ["25", "35", "1330"], "mapping_type": "isco_group_cluster", "note": "Mapped to ICT managers, software/systems/network professionals (ISCO 25xx), and ICT technicians (ISCO 35xx)."},
    "PUBLIC-RELATIONS": {"isco_prefixes": ["2432", "1222"], "mapping_type": "isco_group_cluster", "note": "Mapped to public relations professionals and advertising/PR managers."},
    "SALES": {"isco_prefixes": ["2433", "2434", "3322", "522", "524"], "mapping_type": "isco_group_cluster", "note": "Broad bucket mapped to technical/ICT sales, commercial representatives, and retail sales workers."},
    "TEACHER": {"isco_prefixes": ["231", "232", "233", "234", "235"], "mapping_type": "exact_and_isco_group", "note": "Matches ESCO altLabel 'teacher' and teaching professionals across education levels (ISCO 23xx)."},
}

# Short/generic English words excluded from automatic phrase matching to prevent absurd false positives
# (e.g., ESCO altLabel "reporting" matching inside "financial reporting" -> "journalism")
STOP_SKILL_LABELS = {
    "work", "time", "read", "write", "plan", "lead", "talk", "sell", "cook",
    "draw", "sing", "play", "move", "drive", "clean", "test", "code", "help",
    "call", "use", "make", "take", "give", "keep", "find", "show", "tell",
    "reporting", "planning", "design", "analysis", "writing", "support",
    "testing", "management", "training", "marketing", "accounting", "sales",
    "operations", "services", "systems", "products", "research", "quality",
    "safety", "control", "review", "audit", "budget", "cost", "data", "media",
    "care", "health", "legal", "team", "staff", "tools", "build", "create",
    "develop", "maintain", "monitor", "prepare", "process", "record", "report",
    "risk", "security", "software", "hardware", "network", "database", "cloud",
    "office", "excel", "word", "power", "present", "schedule", "inventory",
    "client", "customer", "vendor", "partner", "member", "store", "order",
    "delivery", "transport", "travel", "food", "menu", "kitchen", "restaurant",
}

PAREN_QUALIFIER_PAT = re.compile(r"\s*\((?:computer programming|programming language|web framework|database|markup language|scripting language|query language)\)\s*", re.IGNORECASE)


def short_id(uri: str) -> str:
    """Extract compact UUID/id tail from ESCO URI."""
    return str(uri).rstrip("/").rsplit("/", 1)[-1]


def parse_alt_labels(val) -> list[str]:
    if pd.isna(val):
        return []
    items = []
    seen = set()
    for line in re.split(r"[\n|]+", str(val)):
        s = line.strip()
        low = s.lower()
        if s and low not in seen:
            seen.add(low)
            items.append(s)
    return items


def main():
    occ_df = pd.read_csv(DATASET_DIR / "occupations_en.csv", low_memory=False)
    sk_df = pd.read_csv(DATASET_DIR / "skills_en.csv", low_memory=False)
    osr_df = pd.read_csv(DATASET_DIR / "occupationSkillRelations_en.csv", low_memory=False)
    ssr_df = pd.read_csv(DATASET_DIR / "skillSkillRelations_en.csv", low_memory=False)
    isco_df = pd.read_csv(DATASET_DIR / "ISCOGroups_en.csv", low_memory=False)

    # 1. ISCO Group lookup
    isco_lookup = {}
    for _, row in isco_df.iterrows():
        code = str(row["code"]).strip()
        isco_lookup[code] = {
            "code": code,
            "label": str(row["preferredLabel"]).strip(),
            "description": "" if pd.isna(row.get("description")) else str(row["description"]).strip(),
        }

    # 2. Skills catalog & clean label normalization
    skills_by_id = {}
    term_to_skill_ids = defaultdict(set)
    # Build fast lookup keyed by lowercase first word (and normalized phrase)
    first_word_index = defaultdict(list)
    seen_phrase_sid = set()

    for _, row in sk_df.iterrows():
        uri = str(row["conceptUri"]).strip()
        sid = short_id(uri)
        label = str(row["preferredLabel"]).strip()
        raw_type = str(row.get("skillType", "skill/competence")).strip().lower()
        # Clean the single noisy label discovered in Phase 1 ("skill/competence knowledge")
        if "knowledge" in raw_type and "skill" in raw_type:
            skill_type = "skill/competence"
        elif "knowledge" in raw_type:
            skill_type = "knowledge"
        else:
            skill_type = "skill/competence"

        reuse = str(row.get("reuseLevel", "sector-specific")).strip().lower()
        desc = "" if pd.isna(row.get("description")) else str(row["description"]).strip()
        alts = parse_alt_labels(row.get("altLabels"))

        skills_by_id[sid] = {
            "id": sid,
            "uri": uri,
            "label": label,
            "skill_type": skill_type,
            "reuse_level": reuse,
            "description": desc[:500],
            "alt_labels": alts[:15],
            "related_skills": [],
        }

        # Index canonical label + altLabels (plus qualifier-stripped forms like "Python (computer programming)" -> "python")
        candidate_terms = [label] + alts
        expanded_terms = []
        for t in candidate_terms:
            expanded_terms.append(t)
            stripped = PAREN_QUALIFIER_PAT.sub(" ", t).strip()
            if stripped and stripped != t and len(stripped) >= 4:
                expanded_terms.append(stripped)

        for term in expanded_terms:
            norm = re.sub(r"\s+", " ", term.lower()).strip()
            # Keep meaningful terms (allow >= 3 chars for well-known acronyms like SQL, AWS, PHP, CSS, SEO, SEM, SAP)
            if (len(norm) < 4 and norm not in {"sql", "aws", "gcp", "php", "css", "seo", "sem", "sap", "ehr", "c++", "c#", "nlp", "gis", "etl"}) or norm in STOP_SKILL_LABELS:
                continue
            # Avoid overly generic long sentence-like altLabels (> 5 words)
            if len(norm.split()) > 5:
                continue
            term_to_skill_ids[norm].add(sid)
            key = (norm, sid)
            if key not in seen_phrase_sid:
                seen_phrase_sid.add(key)
                fw = norm.split()[0]
                first_word_index[fw].append((norm, sid))

    # Deduplicate first-word buckets & sort longest phrase first for clean matching
    for fw in first_word_index:
        first_word_index[fw].sort(key=lambda pair: -len(pair[0]))

    # 3. Skill-to-skill relations
    rel_count = 0
    for _, row in ssr_df.iterrows():
        src = short_id(row["originalSkillUri"])
        dst = short_id(row["relatedSkillUri"])
        if src in skills_by_id and dst in skills_by_id:
            if len(skills_by_id[src]["related_skills"]) < 10:
                skills_by_id[src]["related_skills"].append({
                    "id": dst,
                    "label": skills_by_id[dst]["label"],
                    "relation": str(row.get("relationType", "optional")),
                })
                rel_count += 1

    # 4. Occupation-to-skill relations (essential vs optional)
    occ_essential = defaultdict(list)
    occ_optional = defaultdict(list)
    skill_occ_counts = defaultdict(int)
    for _, row in osr_df.iterrows():
        oid = short_id(row["occupationUri"])
        sid = short_id(row["skillUri"])
        if sid not in skills_by_id:
            continue
        rel = str(row.get("relationType", "optional")).strip().lower()
        if rel == "essential":
            occ_essential[oid].append(sid)
        else:
            occ_optional[oid].append(sid)
        skill_occ_counts[sid] += 1

    # Attach occupation prevalence to skills (useful IDF-like specificity signal!)
    for sid, cnt in skill_occ_counts.items():
        if sid in skills_by_id:
            skills_by_id[sid]["occupation_count"] = int(cnt)

    # 5. Occupations Knowledge Base
    occupations = []
    occ_by_id = {}
    for _, row in occ_df.iterrows():
        uri = str(row["conceptUri"]).strip()
        oid = short_id(uri)
        label = str(row["preferredLabel"]).strip()
        isco_code = str(row.get("iscoGroup", "")).strip()
        isco_major = isco_code[0] if isco_code else ""
        isco_major_name = isco_lookup.get(isco_major, {}).get("label", "Unknown")
        isco_group_name = isco_lookup.get(isco_code, {}).get("label", "")
        desc = "" if pd.isna(row.get("description")) else str(row["description"]).strip()
        alts = parse_alt_labels(row.get("altLabels"))

        ess_ids = occ_essential.get(oid, [])
        opt_ids = occ_optional.get(oid, [])

        occ_entry = {
            "id": oid,
            "uri": uri,
            "label": label,
            "isco_group": isco_code,
            "isco_group_name": isco_group_name,
            "isco_major": isco_major,
            "isco_major_name": isco_major_name,
            "description": desc,
            "alt_labels": alts[:15],
            "essential_skill_ids": ess_ids,
            "optional_skill_ids": opt_ids,
            "essential_count": len(ess_ids),
            "optional_count": len(opt_ids),
        }
        occupations.append(occ_entry)
        occ_by_id[oid] = occ_entry

    # 6. Defensible Category -> ESCO/ISCO mapping
    occ_label_map = {}
    for occ in occupations:
        occ_label_map[occ["label"].lower()] = occ["id"]
        for a in occ["alt_labels"]:
            occ_label_map.setdefault(a.lower(), occ["id"])

    category_mapping = {}
    for cat, cfg in CATEGORY_TO_ESCO_ISCO.items():
        prefixes = cfg["isco_prefixes"]
        phrase = cat.replace("-", " ").lower()
        exact_occ = occ_by_id.get(occ_label_map.get(phrase))
        matched_occs = [
            {"id": o["id"], "label": o["label"], "isco_group": o["isco_group"]}
            for o in occupations
            if any(o["isco_group"].startswith(p) for p in prefixes)
        ]
        category_mapping[cat] = {
            "category": cat,
            "mapping_type": cfg["mapping_type"],
            "isco_prefixes": prefixes,
            "exact_occupation_match": (
                {"id": exact_occ["id"], "label": exact_occ["label"], "isco_group": exact_occ["isco_group"]}
                if exact_occ
                else None
            ),
            "mapped_occupation_count": len(matched_occs),
            "sample_occupations": matched_occs[:10],
            "note": cfg["note"],
        }

    # Save artifacts in models/
    kb_path = MODELS_DIR / "esco_knowledge_base.json"
    kb_payload = {
        "source": "ESCO v1.0.8 (English CSV)",
        "occupation_count": len(occupations),
        "skill_count": len(skills_by_id),
        "isco_group_count": len(isco_lookup),
        "occupations": occupations,
        "skills": list(skills_by_id.values()),
    }
    kb_path.write_text(json.dumps(kb_payload), encoding="utf-8")

    # Compact fast runtime pickle index
    index_path = MODELS_DIR / "esco_skill_index.pkl"
    index_payload = {
        "version": "1.0.8",
        "skills_by_id": skills_by_id,
        "first_word_index": dict(first_word_index),
        "total_indexed_phrases": sum(len(v) for v in first_word_index.values()),
        "total_unique_terms": len(term_to_skill_ids),
    }
    with open(index_path, "wb") as f:
        pickle.dump(index_payload, f, protocol=pickle.HIGHEST_PROTOCOL)

    map_path = MODELS_DIR / "esco_category_mapping.json"
    map_path.write_text(json.dumps(category_mapping, indent=2), encoding="utf-8")

    # Verification test: count mapped occupations & verify zero empty mappings
    unmapped_cats = [c for c, v in category_mapping.items() if v["mapped_occupation_count"] == 0]
    exact_count = sum(1 for v in category_mapping.values() if v["exact_occupation_match"] is not None)

    report_lines = [
        "# Phase 4: ESCO Integration Report",
        "",
        "## Built Artifacts (`models/`)",
        "",
        f"- `models/esco_knowledge_base.json` ({kb_path.stat().st_size / (1024*1024):.2f} MB) — **{len(occupations):,}** occupations, **{len(skills_by_id):,}** standardized skills/knowledge items, **{len(isco_lookup)}** ISCO groups.",
        f"- `models/esco_skill_index.pkl` ({index_path.stat().st_size / (1024*1024):.2f} MB) — fast inverted first-word index over **{index_payload['total_unique_terms']:,}** unique normalized skill & synonym phrases (**{index_payload['total_indexed_phrases']:,}** phrase→skill links).",
        f"- `models/esco_category_mapping.json` — transparent mapping of all **24** `Resume.csv` categories to ESCO ISCO clusters (**{exact_count}** exact preferred/altLabel matches, **{24 - exact_count}** broad ISCO cluster mappings, **{len(unmapped_cats)}** unmapped).",
        "",
        "## Data Integrity & Cleaning Notes",
        "",
        "- Cleaned the 1 noisy `skillType` label (`'skill/competence knowledge'` → `'skill/competence'`).",
        f"- Linked **{rel_count:,}** skill-to-skill relations (`related_skills`) for adjacent/transferable skill discovery.",
        "- Excluded overly generic short words (`len < 4`, stop-verb list) and overly long sentence-like altLabels (`> 5 words`) from automatic phrase matching to minimize false positives.",
        "- Stored `occupation_count` per skill so occupation recommendation scoring can down-weight ultra-generic skills.",
        "",
        "## Category → ESCO/ISCO Coverage Table",
        "",
        "| Category | Mapping Type | ISCO Prefixes | Mapped Occupations | Exact ESCO Match |",
        "|---|---|---|---:|---|",
    ]
    for cat, info in sorted(category_mapping.items()):
        exact_lbl = info["exact_occupation_match"]["label"] if info["exact_occupation_match"] else "— (broad sector)"
        report_lines.append(
            f"| `{cat}` | `{info['mapping_type']}` | `{', '.join(info['isco_prefixes'])}` | {info['mapped_occupation_count']} | {exact_lbl} |"
        )

    rep_path = REPORTS_DIR / "phase4_esco_integration_report.md"
    rep_path.write_text("\n".join(report_lines), encoding="utf-8")

    print(f"Saved ESCO KB:      {kb_path} ({kb_path.stat().st_size / (1024*1024):.2f} MB)")
    print(f"Saved Skill Index:  {index_path} ({index_path.stat().st_size / (1024*1024):.2f} MB)")
    print(f"Saved Cat Mapping:  {map_path}")
    print(f"Saved Report:       {rep_path}")
    print(f"Occupations: {len(occupations)} | Skills: {len(skills_by_id)} | Unique indexed terms: {index_payload['total_unique_terms']}")
    print(f"Exact category matches: {exact_count}/24 | Unmapped categories: {unmapped_cats}")


if __name__ == "__main__":
    main()
