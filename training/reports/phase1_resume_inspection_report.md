# Phase 1 Inspection Report: Kaggle Resume Dataset (`Resume.csv`) + ESCO Compatibility

**Status:** Read-only inspection complete. No models trained, no original files modified.

## 1. Dataset Overview

- **Main file:** `dataset/archive (6)/Resume/Resume.csv` (53.67 MB)
- **Companion PDFs:** 2,484 PDF files under `dataset/archive (6)/data/data/<CATEGORY>/` (counts match CSV across all categories: **True**)
- **ZIP archives inside `dataset/`:** `archive (6).zip`
- **ESCO v1.0.8 CSVs present at `dataset/` root:** 13 files
- **Rows × Columns:** **2,484 rows × 4 columns**
- **Columns & dtypes:** `ID` (`object`), `Resume_str` (`object`), `Resume_html` (`object`), `Category` (`object`)

### Representative Sample Records (8 diverse rows)

| Row | ID | Category | Words | `Resume_str` Preview |
|---:|---|---|---:|---|
| 0 | `16852973` | `HR` | 674 | HR ADMINISTRATOR/MARKETING ASSOCIATE HR ADMINISTRATOR Summary Dedicated Customer Service Manager with 15+ years of experience in Hospitality and Customer Ser... |
| 354 | `19464810` | `TEACHER` | 887 | TEACHER Professional Summary Highly organized and detail-oriented Administrative Professional with more than 10 years experience supplying thorough, organize... |
| 709 | `10466208` | `HEALTHCARE` | 902 | PHARMACEUTICAL SALES REPRESENTATIVE, WOMEN'S HEALTHCARE SPECIALIST Professional Summary Skills PROVEN ADMINISTRATIVE HIGHLY ORGANIZED LEADERSHIP SUPPORT EVEN... |
| 1064 | `10464113` | `SALES` | 937 | SALES EXECUTIVE Summary Sales and Customer Service Professional with proven record of accomplishment growing client list and maintaining existing clients. De... |
| 1418 | `20321582` | `CHEF` | 844 | EXECUTIVE CHEF Professional Summary A Dynamic and accomplished catering and food service professional with prior work in social and corporate markets. Notabl... |
| 1773 | `14554542` | `ENGINEERING` | 1566 | ENGINEERING TECHNICIAN V Experience 04/2014 to 07/2015 Engineering Technician V Company Name － City , State 04/1996 to 07/2015 Engineering Technician V Compa... |
| 2128 | `23602130` | `PUBLIC-RELATIONS` | 368 | MARKETING AND SPECIAL EVENTS COORDINATOR Summary Detail oriented, organized and personable Event Coordinator relocating from the West Coast. In depth underst... |
| 2483 | `37473139` | `AVIATION` | 681 | STOREKEEPER II Professional Summary The purpose of this document is to secure a responsible career position that fully utilizes educational knowledge and exp... |

## 2. Data Quality Report

| Check | Count | Notes |
|---|---:|---|
| Null / missing cells | 0 | Per col: `{"ID": 0, "Resume_str": 0, "Resume_html": 0, "Category": 0}` |
| Empty/blank `Resume_str` | 1 | — |
| Exact duplicate full rows | 0 | — |
| Duplicate `ID` values | 0 | — |
| Exact duplicate `Resume_str` | 2 | — |
| Whitespace/case-normalized duplicate `Resume_str` | 2 | 2 same-category group(s), **0 cross-category group(s)** |
| Short resumes (< 50 words) | 1 | < 100 words: 1 |
| Very long resumes (> 2,000 words) | 29 | > 3,000 words: 7 |
| HTML tags in `Resume_str` | 0 | `Resume_html` with tags: 2,484 / 2,484 |
| HTML entities in `Resume_str` | 0 | e.g., `&amp;`, `&nbsp;` |
| Non-ASCII characters (rows) | 1,929 | Replacement char `\ufffd`: 6 · Mojibake patterns: 3 |

## 3. Category Distribution

- **Total categories:** 24
- **Min / Max samples:** 22 / 120 (imbalance ratio: **5.45×**)
- **Categories < 50 samples:** `{"AUTOMOBILE": 36, "BPO": 22}`
- **Categories < 100 samples:** `{"APPAREL": 97, "DIGITAL-MEDIA": 96, "AGRICULTURE": 63, "AUTOMOBILE": 36, "BPO": 22}`

| Category | Count | Share (%) |
|---|---:|---:|
| `INFORMATION-TECHNOLOGY` | 120 | 4.83% |
| `BUSINESS-DEVELOPMENT` | 120 | 4.83% |
| `ADVOCATE` | 118 | 4.75% |
| `CHEF` | 118 | 4.75% |
| `ENGINEERING` | 118 | 4.75% |
| `ACCOUNTANT` | 118 | 4.75% |
| `FINANCE` | 118 | 4.75% |
| `FITNESS` | 117 | 4.71% |
| `AVIATION` | 117 | 4.71% |
| `SALES` | 116 | 4.67% |
| `BANKING` | 115 | 4.63% |
| `HEALTHCARE` | 115 | 4.63% |
| `CONSULTANT` | 115 | 4.63% |
| `CONSTRUCTION` | 112 | 4.51% |
| `PUBLIC-RELATIONS` | 111 | 4.47% |
| `HR` | 110 | 4.43% |
| `DESIGNER` | 107 | 4.31% |
| `ARTS` | 103 | 4.15% |
| `TEACHER` | 102 | 4.11% |
| `APPAREL` | 97 | 3.90% |
| `DIGITAL-MEDIA` | 96 | 3.86% |
| `AGRICULTURE` | 63 | 2.54% |
| `AUTOMOBILE` | 36 | 1.45% |
| `BPO` | 22 | 0.89% |

## 4. Resume Text Analysis

- **Character length:** min `21`, p5 `2,436`, median `5,886`, mean `6,295.3`, p95 `10,792`, max `38,842`
- **Word count:** min `0`, p5 `302`, median `757`, mean `811.3`, p95 `1,398`, max `5,190`
- **Vocabulary size (unigrams, stop words removed):** **44,759** unique tokens
- **Existing SkillMatch catalog hits:** avg **2.77** skills/resume (median 2.0); **213** resumes had 0 catalog skill hits (highlights value of adding ESCO skills for non-IT sectors!).
- **Top unigrams:** `state` (16,100), `company` (15,088), `city` (15,066), `management` (12,113), `sales` (8,218), `customer` (7,796), `business` (7,771), `skills` (7,711), `new` (6,360), `service` (6,050), `team` (5,920), `development` (5,717), `experience` (5,621), `training` (5,608), `project` (5,332)
- **Top bigrams:** `city state` (14,107), `company city` (9,903), `customer service` (2,999), `project management` (1,190), `current company` (1,177), `microsoft office` (1,144), `university city` (1,105), `high school` (1,066), `business development` (912), `communication skills` (840), `human resources` (813), `public relations` (781)
- **Special technical term counts (resumes containing term):** `{"C++": 64, "C#": 38, ".NET": 29, "SQL": 178, "Python": 40, "Java": 67, "JavaScript": 56, "AWS": 22, "Azure": 11, "Docker": 2, "Excel": 960, "SAP": 189, "HTML": 143, "CSS": 65, "PHP": 44}`

## 5. Data Leakage Investigation

- **Near-duplicate pairs (TF-IDF cosine ≥ 0.90):** **16** pairs (**12** ≥ 0.95; **0** across different categories!)
- **Exact category name appears in full `Resume_str`:** **2,192 / 2,484 (88.2%)**
- **Exact category name appears in FIRST 120 chars (headline):** **1,624 / 2,484 (65.4%)**

**Top headline-leakage categories (first 120 chars):**

- `ENGINEERING`: 118/118 (100.0%) in first 120 chars; 118/118 (100.0%) in full text
- `FINANCE`: 118/118 (100.0%) in first 120 chars; 118/118 (100.0%) in full text
- `HR`: 110/110 (100.0%) in first 120 chars; 110/110 (100.0%) in full text
- `SALES`: 116/116 (100.0%) in first 120 chars; 116/116 (100.0%) in full text
- `ACCOUNTANT`: 117/118 (99.2%) in first 120 chars; 118/118 (100.0%) in full text
- `CONSULTANT`: 114/115 (99.1%) in first 120 chars; 115/115 (100.0%) in full text
- `DESIGNER`: 106/107 (99.1%) in first 120 chars; 107/107 (100.0%) in full text
- `BUSINESS-DEVELOPMENT`: 118/120 (98.3%) in first 120 chars; 118/120 (98.3%) in full text
- `TEACHER`: 100/102 (98.0%) in first 120 chars; 102/102 (100.0%) in full text
- `CHEF`: 98/118 (83.1%) in first 120 chars; 107/118 (90.7%) in full text

## 6. ESCO Compatibility Analysis

- **Direct exact matches (category → ESCO occupation preferred/alt label):** **5 / 24** categories
- **ESCO skill probe (stratified sample of 240 resumes):** **308** of 13,454 ESCO preferred skill labels (len ≥ 5) matched via word-boundary lookup.
- **Sample matched ESCO skills:** advise customers, criminology, legal studies, mergers and acquisitions, warehouse operations, literature, financial products, statistical process control, gather data, communicate with customers, informatica powercenter, systems thinking, apache tomcat, computer forensics, patents, nutrition, business intelligence, telecommunications engineering, adobe photoshop, spanish

**Direct ESCO category matches:**

- `ACCOUNTANT` → exact preferredLabel: 'accountant'
- `ADVOCATE` → exact altLabel: 'advocate'
- `CHEF` → exact preferredLabel: 'chef'
- `DESIGNER` → exact altLabel: 'designer'
- `TEACHER` → exact altLabel: 'teacher'

**Note:** Categories like `INFORMATION-TECHNOLOGY`, `HR`, `BPO`, `BUSINESS-DEVELOPMENT`, `DIGITAL-MEDIA`, `AUTOMOBILE`, `FINANCE`, `HEALTHCARE`, etc. are broad **sector/industry buckets**, NOT single ESCO occupations. They map better to **ISCO groups / multiple ESCO occupations** than 1-to-1 occupation titles.

## 7. SkillMatch AI Compatibility Assessment

| Functionality | Verdict | Why |
|---|---|---|
| **A. Resume classification** | **Suitable** (with leakage controls) | 2,484 real text resumes across 24 labelled categories; must deduplicate/group near-duplicates and test headline-masking so models learn real content rather than title leakage. |
| **B. Resume skill extraction** | **Suitable** | Real full-length resumes across IT & non-IT domains containing rich skill, tool, and experience phrases; pairs very well with ESCO `skills_en.csv` + `altLabels`. |
| **C. Occupation recommendation** | **Partially suitable** | Broad categories (`INFORMATION-TECHNOLOGY`, `ENGINEERING`) can anchor coarse domain routing and be mapped to clusters of ESCO occupations, but individual job titles must be extracted from resume text rather than taken directly from `Category`. |
| **D. Resume-to-job-description matching** | **Not suitable** | Contains NO job descriptions and NO resume–JD relevance/fit labels. |
| **E. Candidate-job relevance scoring** | **Not suitable** | Contains NO ground-truth match scores, recruiter decisions, or shortlist labels required to train or evaluate a supervised relevance scorer. |