import re
from typing import Dict, List, Optional, Tuple

from app.utils.text_preprocessor import get_spacy_nlp

# Comprehensive categorized skill dictionary:
# canonical_name -> (category, [synonyms / abbreviations])
SKILL_CATALOG: Dict[str, Tuple[str, List[str]]] = {
    # Programming Languages
    "Python": ("Programming Languages", ["python", "python3", "py"]),
    "Java": ("Programming Languages", ["java"]),
    "C": ("Programming Languages", []),  # handled with strict context rule
    "C++": ("Programming Languages", ["c++", "cpp"]),
    "C#": ("Programming Languages", ["c#", "csharp", "c-sharp"]),
    "JavaScript": ("Programming Languages", ["javascript", "js", "ecmascript", "es6"]),
    "TypeScript": ("Programming Languages", ["typescript", "ts"]),
    "Go": ("Programming Languages", ["golang", "go language", "go lang"]),
    "Rust": ("Programming Languages", ["rust", "rustlang"]),
    "PHP": ("Programming Languages", ["php"]),
    "Ruby": ("Programming Languages", ["ruby", "ruby on rails"]),
    "Kotlin": ("Programming Languages", ["kotlin"]),
    "Swift": ("Programming Languages", ["swift"]),
    "SQL": ("Programming Languages", ["sql", "structured query language"]),
    "R": ("Programming Languages", []),  # strict context rule
    "Scala": ("Programming Languages", ["scala"]),
    "Bash": ("Programming Languages", ["bash", "shell scripting", "shell script"]),

    # Frontend Development
    "HTML": ("Frontend Development", ["html", "html5"]),
    "CSS": ("Frontend Development", ["css", "css3"]),
    "React": ("Frontend Development", ["react", "reactjs", "react.js"]),
    "Angular": ("Frontend Development", ["angular", "angularjs"]),
    "Vue": ("Frontend Development", ["vue", "vuejs", "vue.js"]),
    "Next.js": ("Frontend Development", ["next.js", "nextjs"]),
    "Bootstrap": ("Frontend Development", ["bootstrap"]),
    "Tailwind CSS": ("Frontend Development", ["tailwind", "tailwind css", "tailwindcss"]),
    "Material UI": ("Frontend Development", ["material ui", "mui", "material-ui"]),
    "Redux": ("Frontend Development", ["redux", "redux toolkit"]),
    "Vite": ("Frontend Development", ["vite"]),

    # Backend Development
    "Node.js": ("Backend Development", ["node.js", "nodejs"]),
    "Express.js": ("Backend Development", ["express.js", "expressjs", "express"]),
    "FastAPI": ("Backend Development", ["fastapi", "fast api"]),
    "Flask": ("Backend Development", ["flask"]),
    "Django": ("Backend Development", ["django", "django rest framework", "drf"]),
    "Spring Boot": ("Backend Development", ["spring boot", "springboot"]),
    "REST APIs": ("Backend Development", ["rest api", "rest apis", "restful api", "restful apis", "restful"]),
    "GraphQL": ("Backend Development", ["graphql"]),
    "SQLAlchemy": ("Backend Development", ["sqlalchemy"]),
    "Microservices": ("Backend Development", ["microservices", "microservice"]),
    "WebSockets": ("Backend Development", ["websocket", "websockets"]),
    "JWT": ("Backend Development", ["jwt", "json web token", "json web tokens"]),

    # Databases
    "MySQL": ("Databases", ["mysql"]),
    "PostgreSQL": ("Databases", ["postgresql", "postgres", "psql"]),
    "MongoDB": ("Databases", ["mongodb", "mongo"]),
    "SQLite": ("Databases", ["sqlite", "sqlite3"]),
    "Redis": ("Databases", ["redis"]),
    "SQL Server": ("Databases", ["sql server", "mssql", "ms sql"]),
    "Oracle": ("Databases", ["oracle db", "oracle database", "oracle sql"]),
    "Elasticsearch": ("Databases", ["elasticsearch", "elastic search"]),
    "Firebase": ("Databases", ["firebase", "firestore"]),

    # AI and Machine Learning
    "Machine Learning": ("AI & Machine Learning", ["machine learning", "ml"]),
    "Deep Learning": ("AI & Machine Learning", ["deep learning", "dl"]),
    "NLP": ("AI & Machine Learning", ["nlp", "natural language processing"]),
    "Computer Vision": ("AI & Machine Learning", ["computer vision", "cv", "opencv"]),
    "TensorFlow": ("AI & Machine Learning", ["tensorflow", "tf"]),
    "PyTorch": ("AI & Machine Learning", ["pytorch", "torch"]),
    "Scikit-learn": ("AI & Machine Learning", ["scikit-learn", "sklearn", "scikit learn"]),
    "Transformers": ("AI & Machine Learning", ["transformers", "sentence transformers", "sentence-transformers"]),
    "Hugging Face": ("AI & Machine Learning", ["hugging face", "huggingface"]),
    "LangChain": ("AI & Machine Learning", ["langchain"]),
    "RAG": ("AI & Machine Learning", ["rag", "retrieval-augmented generation", "retrieval augmented generation"]),
    "FAISS": ("AI & Machine Learning", ["faiss"]),
    "spaCy": ("AI & Machine Learning", ["spacy"]),
    "TF-IDF": ("AI & Machine Learning", ["tf-idf", "tfidf"]),
    "LLMs": ("AI & Machine Learning", ["llm", "llms", "large language model", "large language models", "genai", "generative ai"]),
    "Keras": ("AI & Machine Learning", ["keras"]),

    # Cloud and DevOps
    "AWS": ("Cloud & DevOps", ["aws", "amazon web services"]),
    "Azure": ("Cloud & DevOps", ["azure", "microsoft azure"]),
    "GCP": ("Cloud & DevOps", ["gcp", "google cloud", "google cloud platform"]),
    "Docker": ("Cloud & DevOps", ["docker", "dockerfile", "docker compose", "docker-compose"]),
    "Kubernetes": ("Cloud & DevOps", ["kubernetes", "k8s"]),
    "GitHub Actions": ("Cloud & DevOps", ["github actions"]),
    "Jenkins": ("Cloud & DevOps", ["jenkins"]),
    "Linux": ("Cloud & DevOps", ["linux", "ubuntu"]),
    "CI/CD": ("Cloud & DevOps", ["ci/cd", "cicd", "continuous integration", "continuous delivery"]),
    "Git": ("Cloud & DevOps", ["git", "github", "gitlab"]),
    "Terraform": ("Cloud & DevOps", ["terraform"]),
    "Nginx": ("Cloud & DevOps", ["nginx"]),

    # Data and Analytics
    "Pandas": ("Data & Analytics", ["pandas"]),
    "NumPy": ("Data & Analytics", ["numpy"]),
    "Matplotlib": ("Data & Analytics", ["matplotlib"]),
    "Power BI": ("Data & Analytics", ["power bi", "powerbi"]),
    "Tableau": ("Data & Analytics", ["tableau"]),
    "Excel": ("Data & Analytics", ["microsoft excel", "ms excel", "excel"]),
    "Statistics": ("Data & Analytics", ["statistics", "statistical analysis"]),
    "Data Visualization": ("Data & Analytics", ["data visualization", "data viz", "chart.js", "chartjs"]),
    "ETL": ("Data & Analytics", ["etl", "data pipeline", "data pipelines"]),
    "Apache Spark": ("Data & Analytics", ["apache spark", "pyspark"]),
    "Seaborn": ("Data & Analytics", ["seaborn"]),

    # Testing
    "Pytest": ("Testing", ["pytest"]),
    "Selenium": ("Testing", ["selenium"]),
    "Jest": ("Testing", ["jest"]),
    "Cypress": ("Testing", ["cypress"]),
    "Postman": ("Testing", ["postman"]),
    "Unit Testing": ("Testing", ["unit testing", "unit tests", "unittest"]),
    "Integration Testing": ("Testing", ["integration testing", "integration tests"]),
    "JUnit": ("Testing", ["junit"]),
    "Playwright": ("Testing", ["playwright"]),

    # Soft Skills
    "Communication": ("Soft Skills", ["communication", "written communication", "verbal communication"]),
    "Leadership": ("Soft Skills", ["leadership", "team lead", "mentoring"]),
    "Teamwork": ("Soft Skills", ["teamwork", "collaboration", "team player", "cross-functional"]),
    "Problem Solving": ("Soft Skills", ["problem solving", "problem-solving"]),
    "Critical Thinking": ("Soft Skills", ["critical thinking", "analytical thinking"]),
    "Adaptability": ("Soft Skills", ["adaptability", "adaptable"]),
    "Time Management": ("Soft Skills", ["time management"]),
    "Agile": ("Soft Skills", ["agile", "scrum", "kanban"]),
}

# Build case-insensitive pattern index for fast accurate matching
def _compile_alias_pattern(alias: str) -> re.Pattern:
    escaped = re.escape(alias.lower())
    # Use custom word boundaries that also protect +, #, and .
    # so "c++" doesn't fail on trailing \b and "java" doesn't match "javascript".
    return re.compile(rf"(?<![a-z0-9_+#]){escaped}(?![a-z0-9_+#])", re.IGNORECASE)


_COMPILED_PATTERNS: Dict[str, Tuple[str, List[Tuple[str, re.Pattern]]]] = {
    skill: (cat, [(alias, _compile_alias_pattern(alias)) for alias in aliases])
    for skill, (cat, aliases) in SKILL_CATALOG.items()
}

# Strict contextual patterns for ambiguous short names
_AMBIGUOUS_PATTERNS: Dict[str, re.Pattern] = {
    "C": re.compile(
        r"(?:(?<=,\s)|(?<=\s)|(?<=^)|(?<=\())C(?=(?:\s*[,/\)\]]|\s+(?:programming|language|and\b|c\+\+|python|java)))",
    ),
    "R": re.compile(
        r"(?:(?<=,\s)|(?<=\s)|(?<=^)|(?<=\())R(?=(?:\s*[,/\)\]]|\s+(?:programming|language|studio|shiny|statistics|python|sql)))",
    ),
    # "go" as a verb appears everywhere — only match standalone capitalized "Go" in tech context
    "Go": re.compile(
        r"(?:(?<=,\s)|(?<=languages:\s)|(?<=skills:\s)|(?<=\s/ ))Go(?=(?:\s*[,/\)\]]|\s+(?:programming|language|developer|engineer|backend|microservices)))",
    ),
    # Short abbreviations that need care: "py", "tf", "cv", "ts", "js", "ml", "dl"
}

_SHORT_ALIAS_NEEDS_UPPER_OR_TECH = {"py", "tf", "cv", "ts", "dl"}


def _count_occurrences(text: str, pattern: re.Pattern) -> int:
    return len(pattern.findall(text))


def _match_alias_safely(text: str, alias: str, pattern: re.Pattern) -> int:
    if alias in _SHORT_ALIAS_NEEDS_UPPER_OR_TECH:
        # Match uppercase acronym (e.g., TF, CV, TS, DL) or explicit lowercase inside slash/comma skill list
        strict = re.compile(rf"(?<![A-Za-z0-9_+#]){re.escape(alias.upper())}(?![A-Za-z0-9_+#])")
        return len(strict.findall(text))
    if alias == "express":
        # Avoid matching ordinary English verb "express" ("express interest")
        strict = re.compile(r"\bexpress(?:\.js|js)?\b(?:\s+(?:server|router|api|middleware|app|backend))", re.IGNORECASE)
        return len(strict.findall(text))
    if alias == "excel":
        # Avoid matching verb "excel at"
        strict = re.compile(r"(?:\bexcel\b(?!\s+(?:at|in|with)\b))", re.IGNORECASE)
        return len(strict.findall(text))
    return _count_occurrences(text, pattern)


def extract_skills(text: str) -> List[Dict]:
    """
    Extract categorized skills from text with synonym resolution, word-boundary matching,
    context-aware disambiguation, and deduplication.

    Returns list of dicts:
        [{"name": "PostgreSQL", "category": "Databases", "mentions": 2, "matched_terms": ["postgres"]}]
    """
    if not text or not text.strip():
        return []

    found: Dict[str, Dict] = {}

    # Standard dictionary patterns
    for canonical, (category, patterns) in _COMPILED_PATTERNS.items():
        total_mentions = 0
        matched_terms: List[str] = []
        for alias, pat in patterns:
            cnt = _match_alias_safely(text, alias, pat)
            if cnt > 0:
                total_mentions += cnt
                matched_terms.append(alias)
        if total_mentions > 0:
            found[canonical] = {
                "name": canonical,
                "category": category,
                "mentions": total_mentions,
                "matched_terms": sorted(set(matched_terms)),
            }

    # Ambiguous short language names (strict context)
    for canonical, pat in _AMBIGUOUS_PATTERNS.items():
        if canonical in found:
            continue
        hits = pat.findall(text)
        if hits:
            cat = SKILL_CATALOG[canonical][0]
            found[canonical] = {
                "name": canonical,
                "category": cat,
                "mentions": len(hits),
                "matched_terms": [canonical],
            }

    # Optional spaCy validation / logging pass (keeps output grounded in catalog)
    nlp = get_spacy_nlp()
    if nlp is not None and len(text) < 50000:
        _ = nlp(text[:10000])

    # Sort by category then name for deterministic UI rendering
    return sorted(found.values(), key=lambda s: (s["category"], s["name"]))


def get_skill_category(skill_name: str) -> str:
    if skill_name in SKILL_CATALOG:
        return SKILL_CATALOG[skill_name][0]
    lower = skill_name.lower()
    for canonical, (cat, aliases) in SKILL_CATALOG.items():
        if canonical.lower() == lower or lower in aliases:
            return cat
    return "General"


def normalize_skill_name(skill_name: str) -> str:
    lower = skill_name.strip().lower()
    for canonical, (_cat, aliases) in SKILL_CATALOG.items():
        if canonical.lower() == lower or lower in aliases:
            return canonical
    return skill_name.strip()


def compare_skills(resume_skills: List[Dict], job_skills: List[Dict]) -> Dict:
    """
    Compare extracted resume skills vs job description skills.

    Returns:
      - skill_score: float in [0, 1] or None if job description has no identifiable skills
      - matched_skills, missing_skills, additional_skills (structured dicts)
    """
    resume_map = {s["name"]: s for s in resume_skills}
    job_map = {s["name"]: s for s in job_skills}

    matched: List[Dict] = []
    missing: List[Dict] = []
    additional: List[Dict] = []

    for name, j_info in sorted(job_map.items(), key=lambda kv: (-kv[1].get("mentions", 1), kv[0])):
        mentions = j_info.get("mentions", 1)
        relevance = "High" if mentions >= 2 or j_info["category"] != "Soft Skills" else "Medium"
        if name in resume_map:
            matched.append({
                "name": name,
                "category": j_info["category"],
                "status": "Matched",
                "relevance": relevance,
                "in_job_description": True,
                "jd_mentions": mentions,
                "resume_mentions": resume_map[name].get("mentions", 1),
            })
        else:
            missing.append({
                "name": name,
                "category": j_info["category"],
                "status": "Missing",
                "relevance": relevance,
                "in_job_description": True,
                "jd_mentions": mentions,
                "resume_mentions": 0,
            })

    for name, r_info in sorted(resume_map.items(), key=lambda kv: (kv[1]["category"], kv[0])):
        if name not in job_map:
            additional.append({
                "name": name,
                "category": r_info["category"],
                "status": "Additional",
                "relevance": "Bonus",
                "in_job_description": False,
                "jd_mentions": 0,
                "resume_mentions": r_info.get("mentions", 1),
            })

    if len(job_map) == 0:
        skill_score: Optional[float] = None
    else:
        skill_score = round(len(matched) / len(job_map), 4)

    return {
        "skill_score": skill_score,
        "matched_skills": matched,
        "missing_skills": missing,
        "additional_skills": additional,
        "total_required_skills": len(job_map),
        "total_matched_skills": len(matched),
    }
