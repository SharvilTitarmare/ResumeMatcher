# Phase 3: Exploratory Data Analysis Report

**Dataset:** `training/processed/resumes_cleaned.csv` (2,481 resumes, 24 categories)

## Generated Charts (`training/reports/`)

1. `eda_category_distribution.png` — Category counts, percentages, mean line, and minority class highlighting.
2. `eda_resume_length_distribution.png` — Word count histogram and boxplot (median, P5, P95).
3. `eda_length_by_category.png` — Median & mean word count per category.
4. `eda_top_skills_and_terms.png` — Top 20 SkillMatch catalog skills and 15 selected technical terms.
5. `eda_top_unigrams_bigrams.png` — Top 20 cleaned unigrams and top 15 cleaned bigrams (post placeholder removal).
6. `eda_category_leakage_impact.png` — Exact category phrase presence in `clean_text_full` vs. `clean_text_masked`.

## Key Quantitative Findings

- **Class balance:** Mean **103.4** ± **26.0** resumes/category; imbalance ratio **5.45×** (`BPO`: 22, `AUTOMOBILE`: 36, `AGRICULTURE`: 63 vs. `INFORMATION-TECHNOLOGY`: 120).
- **Cleaned word count:** min `93`, P5 `282`, median **`726`**, mean **`780.6`**, P95 `1354`, max `5,160`.
- **Shortest median categories:** `{"SALES": 666.0, "FITNESS": 685.0, "TEACHER": 686.5}`
- **Longest median categories:** `{"CONSULTANT": 800.0, "INFORMATION-TECHNOLOGY": 811.5, "BPO": 849.0}`
- **Cleaned vocabulary size:** **44,434** unique unigrams (len ≥ 3, stop words removed).
- **Top 10 unigrams (cleaned):** `management` (12,110), `sales` (8,218), `customer` (7,793), `business` (7,769), `skills` (7,701), `new` (6,359), `service` (6,046), `team` (5,918), `development` (5,717), `experience` (5,617)
- **Top 10 bigrams (cleaned):** `customer service` (2,996), `project management` (1,190), `microsoft office` (1,144), `high school` (1,066), `business development` (912), `communication skills` (839), `human resources` (813), `public relations` (780), `social media` (760), `bachelor science` (719)
- **Top 10 SkillMatch catalog skills:** `Communication` (1295), `Leadership` (1110), `Excel` (929), `Teamwork` (708), `Problem Solving` (508), `Time Management` (377), `SQL` (178), `Critical Thinking` (171), `Statistics` (166), `HTML` (157)
- **Resumes with 0 catalog skills:** **212 / 2,481** (avg 2.78 skills/resume).

## Implications for Phase 4 & Phase 5

- Use **`class_weight='balanced'`** and report **macro-F1** so small classes (`BPO`, `AUTOMOBILE`, `AGRICULTURE`) are not masked by larger classes.
- Placeholder removal successfully eliminated `company name` and `city state` noise from the top n-grams.
- Evaluate Phase 5 classifiers on **both** `clean_text_full` and `clean_text_masked` to quantify exact headline/label-leakage impact.
- Non-IT sectors rely heavily on domain-specific skills absent from SkillMatch's current IT-focused catalog — justifying **Phase 4 ESCO integration**.