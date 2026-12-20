# Phase 1: Dataset Analysis Report — ESCO v1.0.8 (English CSV)

**Dataset Directory:** `C:\Users\sharv\.gemini\antigravity\scratch\SkillMatch\dataset`  
**Total CSV Files:** 13

## Executive Summary & Critical Finding

This dataset is **ESCO v1.0.8** (*European Skills, Competences, Qualifications and Occupations*).
It is a **structured occupational & skills taxonomy / ontology**, **NOT** a dataset of candidate resumes
and **NOT** a dataset of labelled resume-to-job-description relevance pairs.

### What You CAN and CANNOT Train Directly on This Dataset

| ML Task | Directly Supported by ESCO v1.0.8? | Explanation |
|---|---|---|
| **Candidate Resume Classification** (raw resumes -> category) | **No** | No candidate resume documents are present in any file. |
| **Supervised Resume-to-Job Matching** (resume + JD -> match score) | **No** | No resume-JD pairs or human relevance/hiring labels exist. |
| **Skill/Competence -> Occupation/ISCO Group Classification** | **Yes** | `occupations_en.csv` + `occupationSkillRelations_en.csv` + `ISCOGroups_en.csv` map occupations, descriptions, and skills to ISCO hierarchy groups. |
| **Skill Type / Reuse-Level Classification** | **Yes** | `skills_en.csv` has labelled `skillType` (knowledge vs skill/competence) and `reuseLevel` (transversal, sector-specific, occupation-specific, cross-sector). |
| **Occupation <-> Skill Knowledge Graph & Skill Gap Recommender** | **Yes (huge upgrade!)** | 120k+ occupation-to-skill (`essential` / `optional`) links + skill-to-skill relations can dramatically expand SkillMatch's dictionary, synonyms, and role-to-skill matching! |

## File Overview Table

| File | Rows | Columns | Size (KB) | Duplicate Rows | Any Missing Values? |
|---|---:|---:|---:|---:|---|
| `broaderRelationsOccPillar_en.csv` | 3,551 | 4 | 490.6 | 0 | No |
| `broaderRelationsSkillPillar_en.csv` | 20,856 | 4 | 3,263.6 | 0 | No |
| `conceptSchemes_en.csv` | 15 | 6 | 714.3 | 0 | Yes (24 cells) |
| `ictSkillsCollection_en.csv` | 21 | 9 | 13.1 | 0 | Yes (15 cells) |
| `ISCOGroups_en.csv` | 619 | 7 | 943.3 | 0 | Yes (619 cells) |
| `languageSkillsCollection_en.csv` | 345 | 9 | 132.2 | 0 | Yes (53 cells) |
| `occupations_en.csv` | 2,942 | 14 | 2,688.9 | 0 | Yes (8,576 cells) |
| `occupationSkillRelations_en.csv` | 114,393 | 4 | 19,064.5 | 0 | No |
| `skillGroups_en.csv` | 673 | 11 | 311.7 | 0 | Yes (3,271 cells) |
| `skills_en.csv` | 13,485 | 13 | 8,550.6 | 0 | Yes (40,681 cells) |
| `skillsHierarchy_en.csv` | 656 | 14 | 316.1 | 0 | Yes (1,661 cells) |
| `skillSkillRelations_en.csv` | 5,971 | 5 | 1,028.0 | 0 | No |
| `transversalSkillsCollection_en.csv` | 107 | 9 | 68.8 | 0 | Yes (19 cells) |

## Key Quantitative Findings

- **Occupations (`occupations_en.csv`):** 2,942 unique occupations across 426 ISCO groups.
- **IT Professionals (ISCO 25xx):** 63 occupations; **IT Technicians (ISCO 35xx):** 24 occupations.
- **Skills & Knowledge (`skills_en.csv`):** 13,485 entries (12,983 have synonym `altLabels`).
- **Occupation-to-Skill Relations (`occupationSkillRelations_en.csv`):** 114,393 links.
- **Skill-to-Skill Relations (`skillSkillRelations_en.csv`):** 5,971 links.
- **Collections:** ICT=21, Languages=345, Transversal=107.

### Occupation Distribution by ISCO Major Group (1-digit)

| Major Code | Major Group Name | Occupation Count |
|---|---|---:|
| `0` | Armed forces occupations | 21 |
| `1` | Managers | 327 |
| `2` | Professionals | 804 |
| `3` | Technicians and associate professionals | 647 |
| `4` | Clerical support workers | 88 |
| `5` | Service and sales workers | 204 |
| `6` | Skilled agricultural, forestry and fishery workers | 45 |
| `7` | Craft and related trades workers | 385 |
| `8` | Plant and machine operators and assemblers | 347 |
| `9` | Elementary occupations | 74 |

### Skill Type & Reuse Level Distributions (`skills_en.csv`)

- **skillType:** `{"skill/competence": 10582, "knowledge": 2902, "skill/competence knowledge": 1}`
- **reuseLevel:** `{"sector-specific": 6412, "cross-sector": 3643, "occupation-specific": 2977, "transversal": 453}`

### Occupation-Skill Relation Distribution (`occupationSkillRelations_en.csv`)

- **relationType:** `{"essential": 60192, "optional": 54201}`
- **skillType:** `{"skill/competence": 83856, "knowledge": 30537}`

## Per-File Column Schemas & Missing Values

### `broaderRelationsOccPillar_en.csv` (3,551 rows × 4 cols)

| Column | Dtype | Missing | Missing % | Unique Values |
|---|---|---:|---:|---:|
| `conceptType` | `object` | 0 | 0.0% | 2 |
| `conceptUri` | `object` | 0 | 0.0% | 3,551 |
| `broaderType` | `object` | 0 | 0.0% | 2 |
| `broaderUri` | `object` | 0 | 0.0% | 876 |

**Sample rows (first 2):**

- Row 0: `conceptType`=ISCOGroup, `conceptUri`=http://data.europa.eu/esco/isco/C01, `broaderType`=ISCOGroup, `broaderUri`=http://data.europa.eu/esco/isco/C0
- Row 1: `conceptType`=ISCOGroup, `conceptUri`=http://data.europa.eu/esco/isco/C011, `broaderType`=ISCOGroup, `broaderUri`=http://data.europa.eu/esco/isco/C01

### `broaderRelationsSkillPillar_en.csv` (20,856 rows × 4 cols)

| Column | Dtype | Missing | Missing % | Unique Values |
|---|---|---:|---:|---:|
| `conceptType` | `object` | 0 | 0.0% | 2 |
| `conceptUri` | `object` | 0 | 0.0% | 14,153 |
| `broaderType` | `object` | 0 | 0.0% | 2 |
| `broaderUri` | `object` | 0 | 0.0% | 2,860 |

**Sample rows (first 2):**

- Row 0: `conceptType`=SkillGroup, `conceptUri`=http://data.europa.eu/esco/isced-f/00, `broaderType`=SkillGroup, `broaderUri`=http://data.europa.eu/esco/skill/K
- Row 1: `conceptType`=SkillGroup, `conceptUri`=http://data.europa.eu/esco/isced-f/000, `broaderType`=SkillGroup, `broaderUri`=http://data.europa.eu/esco/isced-f/00

### `conceptSchemes_en.csv` (15 rows × 6 cols)

| Column | Dtype | Missing | Missing % | Unique Values |
|---|---|---:|---:|---:|
| `conceptType` | `object` | 0 | 0.0% | 1 |
| `conceptSchemeUri` | `object` | 0 | 0.0% | 15 |
| `preferredLabel` | `object` | 0 | 0.0% | 15 |
| `title` | `object` | 12 | 80.0% | 3 |
| `description` | `object` | 12 | 80.0% | 3 |
| `hasTopConcept` | `object` | 0 | 0.0% | 15 |

**Sample rows (first 2):**

- Row 0: `conceptType`=ConceptScheme, `conceptSchemeUri`=http://data.europa.eu/esco/concept-scheme/isced-f, `preferredLabel`=International standard classification of education: ..., `title`=<NULL>, `description`=<NULL>, `hasTopConcept`=http://data.europa.eu/esco/isced-f/00, http://data.e...
- Row 1: `conceptType`=ConceptScheme, `conceptSchemeUri`=http://data.europa.eu/esco/concept-scheme/isco, `preferredLabel`=ISCO 2008, `title`=<NULL>, `description`=<NULL>, `hasTopConcept`=http://data.europa.eu/esco/isco/C7, http://data.euro...

### `ictSkillsCollection_en.csv` (21 rows × 9 cols)

| Column | Dtype | Missing | Missing % | Unique Values |
|---|---|---:|---:|---:|
| `conceptType` | `object` | 0 | 0.0% | 1 |
| `conceptUri` | `object` | 0 | 0.0% | 21 |
| `skillType` | `object` | 0 | 0.0% | 2 |
| `reuseLevel` | `object` | 0 | 0.0% | 1 |
| `preferredLabel` | `object` | 0 | 0.0% | 21 |
| `altLabels` | `object` | 15 | 71.43% | 6 |
| `description` | `object` | 0 | 0.0% | 21 |
| `broaderConceptUri` | `object` | 0 | 0.0% | 19 |
| `broaderConceptPT` | `object` | 0 | 0.0% | 19 |

**Sample rows (first 2):**

- Row 0: `conceptType`=KnowledgeSkillCompetence, `conceptUri`=http://data.europa.eu/esco/skill/14832d87-2f2f-4895-..., `skillType`=skill/competence, `reuseLevel`=transversal, `preferredLabel`=solve technical problems, `altLabels`=<NULL> *(+3 more cols)*
- Row 1: `conceptType`=KnowledgeSkillCompetence, `conceptUri`=http://data.europa.eu/esco/skill/16a00c69-9c74-4c37-..., `skillType`=skill/competence, `reuseLevel`=transversal, `preferredLabel`=engage in citizenship through digital technologies, `altLabels`=apply e-services | use e-services | able to use e-se... *(+3 more cols)*

### `ISCOGroups_en.csv` (619 rows × 7 cols)

| Column | Dtype | Missing | Missing % | Unique Values |
|---|---|---:|---:|---:|
| `conceptType` | `object` | 0 | 0.0% | 1 |
| `conceptUri` | `object` | 0 | 0.0% | 619 |
| `code` | `int64` | 0 | 0.0% | 613 |
| `preferredLabel` | `object` | 0 | 0.0% | 582 |
| `altLabels` | `float64` | 619 | 100.0% | 0 |
| `inScheme` | `object` | 0 | 0.0% | 2 |
| `description` | `object` | 0 | 0.0% | 619 |

**Sample rows (first 2):**

- Row 0: `conceptType`=ISCOGroup, `conceptUri`=http://data.europa.eu/esco/isco/C0, `code`=0, `preferredLabel`=Armed forces occupations, `altLabels`=<NULL>, `inScheme`=http://data.europa.eu/esco/concept-scheme/occupation... *(+1 more cols)*
- Row 1: `conceptType`=ISCOGroup, `conceptUri`=http://data.europa.eu/esco/isco/C01, `code`=1, `preferredLabel`=Commissioned armed forces officers, `altLabels`=<NULL>, `inScheme`=http://data.europa.eu/esco/concept-scheme/isco, http... *(+1 more cols)*

### `languageSkillsCollection_en.csv` (345 rows × 9 cols)

| Column | Dtype | Missing | Missing % | Unique Values |
|---|---|---:|---:|---:|
| `conceptType` | `object` | 0 | 0.0% | 1 |
| `conceptUri` | `object` | 0 | 0.0% | 345 |
| `skillType` | `object` | 0 | 0.0% | 2 |
| `reuseLevel` | `object` | 0 | 0.0% | 1 |
| `preferredLabel` | `object` | 0 | 0.0% | 345 |
| `altLabels` | `object` | 53 | 15.36% | 292 |
| `description` | `object` | 0 | 0.0% | 345 |
| `broaderConceptUri` | `object` | 0 | 0.0% | 71 |
| `broaderConceptPT` | `object` | 0 | 0.0% | 71 |

**Sample rows (first 2):**

- Row 0: `conceptType`=KnowledgeSkillCompetence, `conceptUri`=http://data.europa.eu/esco/skill/01f10952-cb59-4347-..., `skillType`=skill/competence, `reuseLevel`=transversal, `preferredLabel`=write Hungarian, `altLabels`=writing Hungarian | correspond in written Hungarian ... *(+3 more cols)*
- Row 1: `conceptType`=KnowledgeSkillCompetence, `conceptUri`=http://data.europa.eu/esco/skill/02d68c2b-1722-4440-..., `skillType`=skill/competence, `reuseLevel`=transversal, `preferredLabel`=understand written Korean, `altLabels`=understanding written Korean | read Korean | interpr... *(+3 more cols)*

### `occupations_en.csv` (2,942 rows × 15 cols)

| Column | Dtype | Missing | Missing % | Unique Values |
|---|---|---:|---:|---:|
| `conceptType` | `object` | 0 | 0.0% | 1 |
| `conceptUri` | `object` | 0 | 0.0% | 2,942 |
| `iscoGroup` | `int64` | 0 | 0.0% | 426 |
| `preferredLabel` | `object` | 0 | 0.0% | 2,942 |
| `altLabels` | `object` | 39 | 1.33% | 2,903 |
| `hiddenLabels` | `object` | 2,938 | 99.86% | 4 |
| `status` | `object` | 0 | 0.0% | 1 |
| `modifiedDate` | `object` | 0 | 0.0% | 2,797 |
| `regulatedProfessionNote` | `object` | 0 | 0.0% | 2 |
| `scopeNote` | `object` | 2,663 | 90.52% | 247 |
| `definition` | `object` | 2,936 | 99.8% | 6 |
| `inScheme` | `object` | 0 | 0.0% | 2 |
| `description` | `object` | 0 | 0.0% | 2,942 |
| `code` | `object` | 0 | 0.0% | 2,942 |

**Sample rows (first 2):**

- Row 0: `conceptType`=Occupation, `conceptUri`=http://data.europa.eu/esco/occupation/00030d09-2b3a-..., `iscoGroup`=2166, `preferredLabel`=technical director, `altLabels`=technical and operations director head of technical ..., `hiddenLabels`=<NULL> *(+9 more cols)*
- Row 1: `conceptType`=Occupation, `conceptUri`=http://data.europa.eu/esco/occupation/000e93a3-d956-..., `iscoGroup`=8121, `preferredLabel`=metal drawing machine operator, `altLabels`=metal drawing machine technician metal drawing machi..., `hiddenLabels`=<NULL> *(+9 more cols)*

### `occupationSkillRelations_en.csv` (114,393 rows × 4 cols)

| Column | Dtype | Missing | Missing % | Unique Values |
|---|---|---:|---:|---:|
| `occupationUri` | `object` | 0 | 0.0% | 2,942 |
| `relationType` | `object` | 0 | 0.0% | 2 |
| `skillType` | `object` | 0 | 0.0% | 2 |
| `skillUri` | `object` | 0 | 0.0% | 12,572 |

**Sample rows (first 2):**

- Row 0: `occupationUri`=http://data.europa.eu/esco/occupation/00030d09-2b3a-..., `relationType`=essential, `skillType`=knowledge, `skillUri`=http://data.europa.eu/esco/skill/fed5b267-73fa-461d-...
- Row 1: `occupationUri`=http://data.europa.eu/esco/occupation/00030d09-2b3a-..., `relationType`=essential, `skillType`=skill/competence, `skillUri`=http://data.europa.eu/esco/skill/05bc7677-5a64-4e0c-...

### `skillGroups_en.csv` (673 rows × 11 cols)

| Column | Dtype | Missing | Missing % | Unique Values |
|---|---|---:|---:|---:|
| `conceptType` | `object` | 0 | 0.0% | 1 |
| `conceptUri` | `object` | 0 | 0.0% | 673 |
| `preferredLabel` | `object` | 0 | 0.0% | 525 |
| `altLabels` | `object` | 576 | 85.59% | 55 |
| `hiddenLabels` | `float64` | 673 | 100.0% | 0 |
| `status` | `float64` | 673 | 100.0% | 0 |
| `modifiedDate` | `object` | 656 | 97.47% | 14 |
| `scopeNote` | `object` | 323 | 47.99% | 289 |
| `inScheme` | `object` | 0 | 0.0% | 14 |
| `description` | `object` | 133 | 19.76% | 430 |
| `code` | `object` | 237 | 35.22% | 436 |

**Sample rows (first 2):**

- Row 0: `conceptType`=SkillGroup, `conceptUri`=http://data.europa.eu/esco/isced-f/00, `preferredLabel`=generic programmes and qualifications, `altLabels`=<NULL>, `hiddenLabels`=<NULL>, `status`=<NULL> *(+5 more cols)*
- Row 1: `conceptType`=SkillGroup, `conceptUri`=http://data.europa.eu/esco/isced-f/000, `preferredLabel`=generic programmes and qualifications not further de..., `altLabels`=<NULL>, `hiddenLabels`=<NULL>, `status`=<NULL> *(+5 more cols)*

### `skills_en.csv` (13,485 rows × 13 cols)

| Column | Dtype | Missing | Missing % | Unique Values |
|---|---|---:|---:|---:|
| `conceptType` | `object` | 0 | 0.0% | 1 |
| `conceptUri` | `object` | 0 | 0.0% | 13,485 |
| `skillType` | `object` | 0 | 0.0% | 3 |
| `reuseLevel` | `object` | 0 | 0.0% | 4 |
| `preferredLabel` | `object` | 0 | 0.0% | 13,485 |
| `altLabels` | `object` | 502 | 3.72% | 12,983 |
| `hiddenLabels` | `object` | 13,452 | 99.76% | 33 |
| `status` | `object` | 0 | 0.0% | 1 |
| `modifiedDate` | `object` | 0 | 0.0% | 12,888 |
| `scopeNote` | `object` | 13,245 | 98.22% | 230 |
| `definition` | `object` | 13,482 | 99.98% | 3 |
| `inScheme` | `object` | 0 | 0.0% | 28 |
| `description` | `object` | 0 | 0.0% | 13,482 |

**Sample rows (first 2):**

- Row 0: `conceptType`=KnowledgeSkillCompetence, `conceptUri`=http://data.europa.eu/esco/skill/0005c151-5b5a-4a66-..., `skillType`=skill/competence, `reuseLevel`=sector-specific, `preferredLabel`=manage musical staff, `altLabels`=manage staff of music coordinate duties of musical s... *(+7 more cols)*
- Row 1: `conceptType`=KnowledgeSkillCompetence, `conceptUri`=http://data.europa.eu/esco/skill/00064735-8fad-454b-..., `skillType`=skill/competence, `reuseLevel`=occupation-specific, `preferredLabel`=supervise correctional procedures, `altLabels`=oversee prison procedures manage correctional proced... *(+7 more cols)*

### `skillsHierarchy_en.csv` (656 rows × 14 cols)

| Column | Dtype | Missing | Missing % | Unique Values |
|---|---|---:|---:|---:|
| `Level 0 URI` | `object` | 0 | 0.0% | 4 |
| `Level 0 preferred term` | `object` | 0 | 0.0% | 4 |
| `Level 1 URI` | `object` | 4 | 0.61% | 24 |
| `Level 1 preferred term` | `object` | 4 | 0.61% | 24 |
| `Level 2 URI` | `object` | 28 | 4.27% | 153 |
| `Level 2 preferred term` | `object` | 28 | 4.27% | 153 |
| `Level 3 URI` | `object` | 181 | 27.59% | 475 |
| `Level 3 preferred term` | `object` | 181 | 27.59% | 475 |
| `Description` | `object` | 132 | 20.12% | 418 |
| `Scope note` | `object` | 312 | 47.56% | 283 |
| `Level 0 code` | `object` | 0 | 0.0% | 4 |
| `Level 1 code` | `object` | 224 | 34.15% | 12 |
| `Level 2 code` | `object` | 236 | 35.98% | 95 |
| `Level 3 code` | `object` | 331 | 50.46% | 325 |

**Sample rows (first 2):**

- Row 0: `Level 0 URI`=http://data.europa.eu/esco/skill/S, `Level 0 preferred term`=skills, `Level 1 URI`=<NULL>, `Level 1 preferred term`=<NULL>, `Level 2 URI`=<NULL>, `Level 2 preferred term`=<NULL> *(+8 more cols)*
- Row 1: `Level 0 URI`=http://data.europa.eu/esco/skill/S, `Level 0 preferred term`=skills, `Level 1 URI`=http://data.europa.eu/esco/skill/S1, `Level 1 preferred term`=communication, collaboration and creativity, `Level 2 URI`=<NULL>, `Level 2 preferred term`=<NULL> *(+8 more cols)*

### `skillSkillRelations_en.csv` (5,971 rows × 5 cols)

| Column | Dtype | Missing | Missing % | Unique Values |
|---|---|---:|---:|---:|
| `originalSkillUri` | `object` | 0 | 0.0% | 3,824 |
| `originalSkillType` | `object` | 0 | 0.0% | 2 |
| `relationType` | `object` | 0 | 0.0% | 2 |
| `relatedSkillType` | `object` | 0 | 0.0% | 2 |
| `relatedSkillUri` | `object` | 0 | 0.0% | 1,992 |

**Sample rows (first 2):**

- Row 0: `originalSkillUri`=http://data.europa.eu/esco/skill/00064735-8fad-454b-..., `originalSkillType`=skill/competence, `relationType`=optional, `relatedSkillType`=knowledge, `relatedSkillUri`=http://data.europa.eu/esco/skill/d4a0744a-508b-4a5e-...
- Row 1: `originalSkillUri`=http://data.europa.eu/esco/skill/000bb1e4-89f0-4b86-..., `originalSkillType`=skill/competence, `relationType`=optional, `relatedSkillType`=knowledge, `relatedSkillUri`=http://data.europa.eu/esco/skill/b70ab677-5781-40b5-...

### `transversalSkillsCollection_en.csv` (107 rows × 9 cols)

| Column | Dtype | Missing | Missing % | Unique Values |
|---|---|---:|---:|---:|
| `conceptType` | `object` | 0 | 0.0% | 1 |
| `conceptUri` | `object` | 0 | 0.0% | 107 |
| `skillType` | `object` | 0 | 0.0% | 2 |
| `reuseLevel` | `object` | 0 | 0.0% | 2 |
| `preferredLabel` | `object` | 0 | 0.0% | 107 |
| `altLabels` | `object` | 19 | 17.76% | 88 |
| `description` | `object` | 0 | 0.0% | 107 |
| `broaderConceptUri` | `object` | 0 | 0.0% | 89 |
| `broaderConceptPT` | `object` | 0 | 0.0% | 89 |

**Sample rows (first 2):**

- Row 0: `conceptType`=KnowledgeSkillCompetence, `conceptUri`=http://data.europa.eu/esco/skill/045f71e6-0699-4169-..., `skillType`=skill/competence, `reuseLevel`=transversal, `preferredLabel`=give advice to others, `altLabels`=make recommendations to others | provide advisory se... *(+3 more cols)*
- Row 1: `conceptType`=KnowledgeSkillCompetence, `conceptUri`=http://data.europa.eu/esco/skill/04fe962b-4017-4eb7-..., `skillType`=skill/competence, `reuseLevel`=transversal, `preferredLabel`=use an application-specific interface, `altLabels`=application-specific interface operating | operate a... *(+3 more cols)*
