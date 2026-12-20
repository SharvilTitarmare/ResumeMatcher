# Phase 4: ESCO Integration Report

## Built Artifacts (`models/`)

- `models/esco_knowledge_base.json` (16.51 MB) — **2,942** occupations, **13,485** standardized skills/knowledge items, **613** ISCO groups.
- `models/esco_skill_index.pkl` (10.30 MB) — fast inverted first-word index over **79,114** unique normalized skill & synonym phrases (**79,803** phrase→skill links).
- `models/esco_category_mapping.json` — transparent mapping of all **24** `Resume.csv` categories to ESCO ISCO clusters (**4** exact preferred/altLabel matches, **20** broad ISCO cluster mappings, **0** unmapped).

## Data Integrity & Cleaning Notes

- Cleaned the 1 noisy `skillType` label (`'skill/competence knowledge'` → `'skill/competence'`).
- Linked **5,907** skill-to-skill relations (`related_skills`) for adjacent/transferable skill discovery.
- Excluded overly generic short words (`len < 4`, stop-verb list) and overly long sentence-like altLabels (`> 5 words`) from automatic phrase matching to minimize false positives.
- Stored `occupation_count` per skill so occupation recommendation scoring can down-weight ultra-generic skills.

## Category → ESCO/ISCO Coverage Table

| Category | Mapping Type | ISCO Prefixes | Mapped Occupations | Exact ESCO Match |
|---|---|---|---:|---|
| `ACCOUNTANT` | `exact_and_isco_group` | `2411, 3313` | 16 | accountant |
| `ADVOCATE` | `exact_and_isco_group` | `2611, 2619, 3411` | 22 | lawyer |
| `AGRICULTURE` | `isco_group_cluster` | `2132, 3142, 61` | 38 | — (broad sector) |
| `APPAREL` | `isco_group_cluster` | `2163, 753` | 52 | — (broad sector) |
| `ARTS` | `isco_group_cluster` | `265, 216` | 95 | — (broad sector) |
| `AUTOMOBILE` | `isco_group_cluster` | `7231, 2144, 3115` | 58 | — (broad sector) |
| `AVIATION` | `isco_group_cluster` | `3153, 3154, 5111, 7232` | 26 | — (broad sector) |
| `BANKING` | `isco_group_cluster` | `2412, 3312, 4211` | 26 | — (broad sector) |
| `BPO` | `isco_group_cluster` | `4222, 4223, 5244, 3343` | 15 | — (broad sector) |
| `BUSINESS-DEVELOPMENT` | `isco_group_cluster` | `1221, 2431, 2432, 3322` | 47 | — (broad sector) |
| `CHEF` | `exact_and_isco_group` | `3434, 5120` | 10 | chef |
| `CONSTRUCTION` | `isco_group_cluster` | `1323, 2142, 3123, 711, 712` | 83 | — (broad sector) |
| `CONSULTANT` | `isco_group_cluster` | `2421, 2413, 2511` | 29 | — (broad sector) |
| `DESIGNER` | `exact_and_isco_group` | `2163, 2166, 2161` | 39 | art director |
| `DIGITAL-MEDIA` | `isco_group_cluster` | `2166, 2431, 2432, 2642` | 72 | — (broad sector) |
| `ENGINEERING` | `isco_group_cluster` | `214, 215, 311` | 266 | — (broad sector) |
| `FINANCE` | `isco_group_cluster` | `2411, 2412, 2413, 3311` | 50 | — (broad sector) |
| `FITNESS` | `isco_group_cluster` | `3422, 3423` | 28 | — (broad sector) |
| `HEALTHCARE` | `isco_group_cluster` | `22, 32` | 108 | — (broad sector) |
| `HR` | `isco_group_cluster` | `1212, 2423, 4416` | 10 | — (broad sector) |
| `INFORMATION-TECHNOLOGY` | `isco_group_cluster` | `25, 35, 1330` | 98 | — (broad sector) |
| `PUBLIC-RELATIONS` | `isco_group_cluster` | `2432, 1222` | 14 | — (broad sector) |
| `SALES` | `isco_group_cluster` | `2433, 2434, 3322, 522, 524` | 89 | — (broad sector) |
| `TEACHER` | `exact_and_isco_group` | `231, 232, 233, 234, 235` | 128 | — (broad sector) |