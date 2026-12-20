from typing import Dict, List
from urllib.parse import quote_plus

from app.utils.skill_extractor import get_skill_category, normalize_skill_name

# Verified official documentation URLs (free, authoritative entry points).
# Note: Prices, ratings, and durations are intentionally NOT fabricated (kept None).
OFFICIAL_DOCS: Dict[str, tuple[str, str]] = {
    "Python": ("Official Python Documentation", "https://docs.python.org/3/tutorial/"),
    "JavaScript": ("MDN Web Docs — JavaScript", "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide"),
    "TypeScript": ("TypeScript Official Handbook", "https://www.typescriptlang.org/docs/handbook/"),
    "Java": ("Oracle Java Tutorials", "https://docs.oracle.com/javase/tutorial/"),
    "C++": ("cppreference C++ Documentation", "https://en.cppreference.com/w/"),
    "C#": ("Microsoft Learn — C# Guide", "https://learn.microsoft.com/en-us/dotnet/csharp/"),
    "Go": ("Official Go Documentation", "https://go.dev/doc/"),
    "Rust": ("The Rust Programming Language Book", "https://doc.rust-lang.org/book/"),
    "SQL": ("PostgreSQL Tutorial & SQL Guide", "https://www.postgresql.org/docs/current/tutorial.html"),
    "HTML": ("MDN Web Docs — HTML", "https://developer.mozilla.org/en-US/docs/Web/HTML"),
    "CSS": ("MDN Web Docs — CSS", "https://developer.mozilla.org/en-US/docs/Web/CSS"),
    "React": ("React Official Documentation", "https://react.dev/learn"),
    "Angular": ("Angular Official Tutorials", "https://angular.dev/tutorials"),
    "Vue": ("Vue.js Official Guide", "https://vuejs.org/guide/introduction.html"),
    "Next.js": ("Next.js Official Documentation", "https://nextjs.org/docs"),
    "Tailwind CSS": ("Tailwind CSS Documentation", "https://tailwindcss.com/docs"),
    "Material UI": ("Material UI Documentation", "https://mui.com/material-ui/getting-started/"),
    "Node.js": ("Node.js Official Learning Guide", "https://nodejs.org/en/learn/getting-started/introduction-to-nodejs"),
    "Express.js": ("Express.js Official Guide", "https://expressjs.com/en/starter/installing.html"),
    "FastAPI": ("FastAPI Official Tutorial", "https://fastapi.tiangolo.com/tutorial/"),
    "Flask": ("Flask Official Quickstart", "https://flask.palletsprojects.com/en/stable/quickstart/"),
    "Django": ("Django Official Tutorial", "https://docs.djangoproject.com/en/stable/intro/tutorial01/"),
    "Spring Boot": ("Spring Boot Official Guides", "https://spring.io/guides"),
    "GraphQL": ("GraphQL Official Learn Guide", "https://graphql.org/learn/"),
    "SQLAlchemy": ("SQLAlchemy 2.0 Tutorial", "https://docs.sqlalchemy.org/en/20/tutorial/"),
    "PostgreSQL": ("PostgreSQL Official Documentation", "https://www.postgresql.org/docs/current/"),
    "MySQL": ("MySQL Official Reference Manual", "https://dev.mysql.com/doc/"),
    "MongoDB": ("MongoDB University & Docs", "https://www.mongodb.com/docs/"),
    "Redis": ("Redis Official Documentation", "https://redis.io/docs/latest/"),
    "Machine Learning": ("Scikit-learn User Guide", "https://scikit-learn.org/stable/user_guide.html"),
    "Deep Learning": ("PyTorch Official Tutorials", "https://pytorch.org/tutorials/"),
    "NLP": ("Hugging Face NLP Course", "https://huggingface.co/learn/nlp-course"),
    "TensorFlow": ("TensorFlow Official Tutorials", "https://www.tensorflow.org/tutorials"),
    "PyTorch": ("PyTorch Official Tutorials", "https://pytorch.org/tutorials/"),
    "Scikit-learn": ("Scikit-learn Official Tutorials", "https://scikit-learn.org/stable/tutorial/index.html"),
    "Transformers": ("Hugging Face Transformers Docs", "https://huggingface.co/docs/transformers/index"),
    "Hugging Face": ("Hugging Face Learn Courses", "https://huggingface.co/learn"),
    "LangChain": ("LangChain Official Documentation", "https://python.langchain.com/docs/introduction/"),
    "spaCy": ("spaCy 101 Official Course", "https://course.spacy.io/en/"),
    "AWS": ("AWS Skill Builder", "https://skillbuilder.aws/"),
    "Azure": ("Microsoft Learn — Azure", "https://learn.microsoft.com/en-us/training/azure/"),
    "GCP": ("Google Cloud Skills Boost", "https://www.cloudskillsboost.google/"),
    "Docker": ("Docker Official Get Started Guide", "https://docs.docker.com/get-started/"),
    "Kubernetes": ("Kubernetes Official Tutorials", "https://kubernetes.io/docs/tutorials/"),
    "GitHub Actions": ("GitHub Actions Documentation", "https://docs.github.com/en/actions"),
    "Jenkins": ("Jenkins Official Documentation", "https://www.jenkins.io/doc/"),
    "Git": ("Pro Git Official Book", "https://git-scm.com/book/en/v2"),
    "Terraform": ("HashiCorp Terraform Tutorials", "https://developer.hashicorp.com/terraform/tutorials"),
    "Pandas": ("Pandas Official Getting Started", "https://pandas.pydata.org/docs/getting_started/index.html"),
    "NumPy": ("NumPy Official Learn Guide", "https://numpy.org/learn/"),
    "Matplotlib": ("Matplotlib Official Tutorials", "https://matplotlib.org/stable/tutorials/index.html"),
    "Power BI": ("Microsoft Learn — Power BI", "https://learn.microsoft.com/en-us/training/powerplatform/power-bi/"),
    "Pytest": ("Pytest Official Documentation", "https://docs.pytest.org/en/stable/getting-started.html"),
    "Selenium": ("Selenium Official Documentation", "https://www.selenium.dev/documentation/"),
    "Jest": ("Jest Official Getting Started", "https://jestjs.io/docs/getting-started"),
    "Cypress": ("Cypress Official Documentation", "https://docs.cypress.io/"),
    "Playwright": ("Playwright Official Documentation", "https://playwright.dev/docs/intro"),
}

# Category -> Roadmap phase ordering
CATEGORY_PHASE: Dict[str, int] = {
    "Programming Languages": 1,
    "Frontend Development": 2,
    "Data & Analytics": 2,
    "Backend Development": 3,
    "Databases": 4,
    "AI & Machine Learning": 4,
    "Testing": 5,
    "Cloud & DevOps": 5,
    "Soft Skills": 5,
    "General": 3,
}

PHASE_TITLES: Dict[int, str] = {
    1: "Phase 1: Core Programming Foundations",
    2: "Phase 2: Frontend & Data Foundations",
    3: "Phase 3: Backend & API Engineering",
    4: "Phase 4: Databases & Applied AI/ML",
    5: "Phase 5: Testing, Cloud, DevOps & Professional Skills",
}


def generate_skill_resources(
    skill_name: str,
    preferred_providers: List[str] | None = None,
) -> List[Dict]:
    """
    Generate legitimate learning resources for a skill using official documentation
    and live provider search URLs.

    Never fabricates course prices, ratings, reviews, or durations (kept None).
    """
    canonical = normalize_skill_name(skill_name)
    category = get_skill_category(canonical)
    phase = CATEGORY_PHASE.get(category, 3)
    q = quote_plus(canonical)

    resources: List[Dict] = []

    if canonical in OFFICIAL_DOCS:
        title, url = OFFICIAL_DOCS[canonical]
        resources.append({
            "skill_name": canonical,
            "category": category,
            "course_title": title,
            "provider": "Official Documentation",
            "course_url": url,
            "resource_type": "official_docs",
            "description": f"Authoritative official guide and reference documentation for {canonical}.",
            "verified_price": None,
            "verified_duration": None,
            "verified_rating": None,
            "relevance_score": 0.98,
            "phase": phase,
        })

    # Provider-specific legitimate search links
    provider_links = [
        (
            "FreeCodeCamp",
            f"FreeCodeCamp Tutorials — {canonical}",
            f"https://www.freecodecamp.org/news/search/?query={q}",
            f"Free community articles and hands-on guides covering {canonical}.",
            0.90,
        ),
        (
            "Coursera",
            f"Coursera Courses — {canonical}",
            f"https://www.coursera.org/search?query={q}",
            f"Browse structured courses and specializations for {canonical} on Coursera (check live pricing and duration on provider site).",
            0.88,
        ),
        (
            "Udemy",
            f"Udemy Courses — {canonical}",
            f"https://www.udemy.com/courses/search/?q={q}",
            f"Browse practical project-based courses for {canonical} on Udemy (check live pricing and ratings on provider site).",
            0.84,
        ),
        (
            "YouTube",
            f"YouTube Tutorials — {canonical}",
            f"https://www.youtube.com/results?search_query={quote_plus(canonical + ' tutorial')}",
            f"Free video walkthroughs and crash courses for {canonical}.",
            0.82,
        ),
    ]

    if category == "Cloud & DevOps":
        if "aws" in canonical.lower():
            provider_links.insert(0, (
                "AWS Skill Builder",
                "AWS Skill Builder Training",
                "https://skillbuilder.aws/",
                "Official AWS training and exam preparation catalog.",
                0.95,
            ))
        elif "azure" in canonical.lower():
            provider_links.insert(0, (
                "Microsoft Learn",
                "Microsoft Learn — Azure Training",
                "https://learn.microsoft.com/en-us/training/azure/",
                "Official Microsoft guided learning paths for Azure.",
                0.95,
            ))
        elif "gcp" in canonical.lower():
            provider_links.insert(0, (
                "Google Cloud Skills Boost",
                "Google Cloud Skills Boost Catalog",
                "https://www.cloudskillsboost.google/catalog",
                "Official hands-on Google Cloud labs and quests.",
                0.95,
            ))

    for provider, title, url, desc, rel in provider_links:
        resources.append({
            "skill_name": canonical,
            "category": category,
            "course_title": title,
            "provider": provider,
            "course_url": url,
            "resource_type": "platform_search",
            "description": desc,
            "verified_price": None,
            "verified_duration": None,
            "verified_rating": None,
            "relevance_score": rel,
            "phase": phase,
        })

    # Boost preferred providers if user configured preferences
    if preferred_providers:
        pref_set = {p.lower() for p in preferred_providers}
        for r in resources:
            if r["provider"].lower() in pref_set:
                r["relevance_score"] = min(1.0, round(r["relevance_score"] + 0.03, 2))

    resources.sort(key=lambda r: -r["relevance_score"])
    return resources


def build_learning_roadmap(recommendations: List[Dict], target_role: str = "") -> List[Dict]:
    """Group recommendations into ordered learning phases."""
    phases: Dict[int, Dict] = {}
    for rec in recommendations:
        p = int(rec.get("phase") or 3)
        if p not in phases:
            phases[p] = {
                "phase": p,
                "title": PHASE_TITLES.get(p, f"Phase {p}"),
                "skills": [],
                "resources": [],
            }
        skill = rec.get("skill_name")
        if skill and skill not in phases[p]["skills"]:
            phases[p]["skills"].append(skill)
        phases[p]["resources"].append(rec)

    return [phases[k] for k in sorted(phases.keys())]
