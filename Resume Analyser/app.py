from flask import Flask, render_template, request
import docx
from pdfminer.high_level import extract_text
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import tempfile
import re

app = Flask(__name__)

# 🔥 Role-based skills
def get_skills_by_role(role):
    roles = {
        "web": ["html", "css", "javascript", "react", "nodejs"],
        "frontend": ["html", "css", "javascript", "react", "bootstrap", "tailwind"],
        "backend": ["nodejs", "express", "django", "flask", "sql", "mongodb"],
        "fullstack": ["html", "css", "javascript", "react", "nodejs", "mongodb"],
        "mobile": ["flutter", "android", "kotlin", "react native"],

        "data": ["python", "pandas", "numpy", "machine learning", "data analysis"],
        "analyst": ["excel", "sql", "power bi", "tableau", "data visualization"],
        "ml": ["python", "machine learning", "tensorflow", "scikit-learn", "deep learning"],
        "ai": ["artificial intelligence", "nlp", "deep learning", "python"],

        "software": ["java", "python", "c++", "data structures", "algorithms"],
        "system": ["operating system", "networking", "linux", "shell scripting"],

        "cyber": ["network security", "cryptography", "ethical hacking", "firewall"],
        "cloud": ["aws", "azure", "gcp", "docker", "kubernetes"],
        "devops": ["ci/cd", "jenkins", "docker", "kubernetes", "linux"],

        "qa": ["testing", "selenium", "manual testing", "automation testing"],

        "uiux": ["figma", "adobe xd", "wireframing", "prototyping"],
        "game": ["unity", "unreal engine", "c#", "game design"],
        "blockchain": ["solidity", "ethereum", "web3", "smart contracts"],

        "general": ["python", "java", "c++", "html", "css"]
    }

    return roles.get(role, roles["general"])


# 📄 Extract text
def extract_resume_text(file):
    filename = file.filename

    if filename.endswith('.pdf'):
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            file.save(tmp.name)
            text = extract_text(tmp.name)
        return text.lower()

    elif filename.endswith('.docx'):
        doc = docx.Document(file)
        return " ".join([para.text for para in doc.paragraphs]).lower()

    else:
        return file.read().decode("utf-8", errors="ignore").lower()


# 🤖 Analysis
def analyze_resume(text, job_desc, skills_db):

    text_lower = re.sub(r'[^a-z0-9+#\s]', ' ', text.lower())
    text_lower = re.sub(r'\s+', ' ', text_lower)

    skills_db = [skill.lower() for skill in skills_db]

    # ✅ Skill matching
    found_skills = []

    for skill in skills_db:
        variations = [skill]

        if skill == "javascript":
            variations += ["js", "java script"]
        if skill == "html":
            variations += ["html5"]
        if skill == "css":
            variations += ["css3"]
        if skill == "nodejs":
            variations += ["node.js", "node js"]

        for v in variations:
            pattern = r"\b" + re.escape(v) + r"\b"
            if re.search(pattern, text_lower):
                found_skills.append(skill)
                break

    missing_skills = list(set(skills_db) - set(found_skills))
    score = int((len(found_skills) / len(skills_db)) * 100)

    suggestions = []

    # 🧠 Detect extra skills
    all_skills_pool = [
        "html", "css", "javascript", "react", "nodejs",
        "python", "sql", "machine learning", "data science", "pandas",
        "java", "c++", "flutter", "aws", "docker", "kubernetes",
        "figma", "testing", "selenium", "excel", "tableau"
    ]

    resume_skills = [
        skill for skill in all_skills_pool
        if re.search(r"\b" + re.escape(skill) + r"\b", text_lower)
    ]

    additional_skills = [s for s in resume_skills if s not in skills_db]

    # 💡 Suggestions
    if additional_skills:
        suggestions.append("Additional skills found: " + ", ".join(additional_skills))

    if "objective" not in text_lower:
        suggestions.append("Add a career objective section")

    if "project" not in text_lower:
        suggestions.append("Add projects to strengthen your resume")

    if len(text.split()) < 200:
        suggestions.append("Resume content is too short")

    if score < 50:
        suggestions.append("Resume needs significant improvement. Add more skills and projects.")

    # 🎯 Job match
    match_score = 0
    if job_desc:
        docs = [text, job_desc]
        cv = CountVectorizer().fit_transform(docs)
        match_score = int(cosine_similarity(cv)[0][1] * 100)

    # 📚 Learning resources
    learning_resources = {
        "html": "https://www.w3schools.com/html/",
        "css": "https://www.w3schools.com/css/",
        "javascript": "https://www.w3schools.com/js/",
        "react": "https://react.dev/learn",
        "nodejs": "https://nodejs.org/en/learn",
        "python": "https://www.w3schools.com/python/",
        "pandas": "https://www.geeksforgeeks.org/python-pandas/",
        "numpy": "https://www.geeksforgeeks.org/numpy/",
        "machine learning": "https://www.coursera.org/learn/machine-learning"
    }

    learning = {
        skill: learning_resources[skill]
        for skill in missing_skills
        if skill in learning_resources
    }

    # 📦 Mini Projects
    project_resources = {
        "react": {"title": "React To-Do App", "link": "https://github.com/topics/react-todo-app"},
        "nodejs": {"title": "Node.js REST API", "link": "https://github.com/topics/nodejs-rest-api"},
        "python": {"title": "Python Data Analyzer", "link": "https://github.com/topics/data-analysis-python"},
        "machine learning": {"title": "ML Project", "link": "https://github.com/topics/machine-learning-project"}
    }

    projects = {
        skill: project_resources[skill]
        for skill in missing_skills
        if skill in project_resources
    }

    return score, found_skills, missing_skills, suggestions, match_score, additional_skills, learning, projects


# 🌐 Routes
@app.route('/')
def home():
    return render_template("index.html")


@app.route('/analyze', methods=['POST'])
def analyze():
    file = request.files['resume']
    job_desc = request.form.get("jobdesc")
    role = request.form.get("role")

    text = extract_resume_text(file)
    skills_db = get_skills_by_role(role)

    score, found, missing, suggestions, match_score, additional, learning, projects = analyze_resume(
        text, job_desc, skills_db
    )

    return render_template("result.html",
                           score=score,
                           found=found,
                           missing=missing,
                           suggestions=suggestions,
                           match_score=match_score,
                           additional=additional,
                           learning=learning,
                           projects=projects)


if __name__ == "__main__":
    app.run(debug=True)