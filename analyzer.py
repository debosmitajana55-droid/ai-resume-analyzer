"""
analyzer.py: the AI / NLP engine (pure Python, no external libraries).

How the "AI" works, step by step:
  1. NLP preprocessing  : lower-case -> tokenize -> remove stop words -> simple stemming
  2. Skill extraction   : match the text against a skills knowledge base (with aliases)
  3. Role prediction    : a Multinomial NAIVE BAYES classifier, written from scratch,
                          trained on example texts for each job role
  4. Job match          : TF-IDF vectors + COSINE SIMILARITY between resume and job description
  5. Rule-based checks  : sections, contact details, action verbs, numbers, length
  6. Weighted score     : everything combined into one ATS-style score out of 100
"""

import math
import re
from collections import Counter

from knowledge import (ACTION_VERBS, IMPLIES, ROLES, SECTION_WEIGHTS, SECTIONS, SKILLS,
                       STOP_WORDS, WEAK_PHRASES)

# ==========================================================================
# 1. NLP preprocessing
# ==========================================================================

def stem(word):
    """Very small stemmer: 'developed', 'developing', 'develops' -> 'develop'."""
    if word.endswith("ies") and len(word) > 5:
        return word[:-3] + "y"                      # technologies -> technology
    for suffix in ("ing", "ed"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            return word[: -len(suffix)]             # developed -> develop
    if word.endswith("s") and not word.endswith(("ss", "us", "is")) and len(word) > 4:
        return word[:-1]                            # databases -> database
    return word


def tokenize(text):
    """Turn raw text into a list of clean, meaningful word tokens."""
    words = re.findall(r"[a-z][a-z0-9+#]*", text.lower())
    return [stem(w) for w in words if w not in STOP_WORDS and len(w) > 1]


def clean_for_keywords(text, drop_first_line=False):
    """Remove e-mails, links (and the name line of a resume) before finding keywords."""
    text = re.sub(r"\S+@\S+|https?://\S+|www\.\S+|\S+\.(com|in|io|org)\S*", " ", text)
    if drop_first_line:
        lines = [l for l in text.splitlines() if l.strip()]
        text = "\n".join(lines[1:])
    return text


def surface_forms(text):
    """Map each stem back to a readable word: 'databas' -> 'database'."""
    forms = {}
    for w in re.findall(r"[a-z][a-z0-9+#]*", text.lower()):
        forms.setdefault(stem(w), w)
    return forms


# ==========================================================================
# 2. Skill extraction (knowledge-base matching)
# ==========================================================================

def _alias_pattern(alias):
    # match the alias as a whole word: "java" must not match inside "javascript"
    return re.compile(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9+#])")


_SKILL_PATTERNS = {
    skill: [_alias_pattern(a) for a in aliases]
    for group in SKILLS.values() for skill, aliases in group.items()
}
_SKILL_CATEGORY = {skill: cat for cat, group in SKILLS.items() for skill in group}
# a single capital "C" (as in "C, C++, Python") is matched on the original text
_C_LANGUAGE = re.compile(r"(?<![A-Za-z0-9+#/])C(?![A-Za-z0-9+#/])")


def extract_skills(text):
    """Return the set of skills mentioned in the text."""
    low = text.lower()
    found = {skill for skill, pats in _SKILL_PATTERNS.items() if any(p.search(low) for p in pats)}
    if _C_LANGUAGE.search(text):
        found.add("C")
    # add skills implied by the ones found (MySQL -> SQL), repeated until nothing new
    changed = True
    while changed:
        extra = {i for s in found for i in IMPLIES.get(s, [])} - found
        found |= extra
        changed = bool(extra)
    return found


def group_by_category(skills):
    groups = {}
    for s in sorted(skills):
        groups.setdefault(_SKILL_CATEGORY.get(s, "Other"), []).append(s)
    return groups


# ==========================================================================
# 3. Naive Bayes classifier (built from scratch)
# ==========================================================================

class NaiveBayes:
    """
    Multinomial Naive Bayes.
      P(role | words) is proportional to P(role) * product of P(word | role)
    We add logs instead of multiplying (to avoid tiny numbers) and use
    Laplace smoothing (+1) so an unseen word does not make the probability 0.
    """

    def fit(self, documents, labels):
        self.classes = sorted(set(labels))
        self.prior = {c: math.log(labels.count(c) / len(labels)) for c in self.classes}
        self.word_counts = {c: Counter() for c in self.classes}
        for doc, label in zip(documents, labels):
            self.word_counts[label].update(doc)
        self.vocab = set(w for c in self.classes for w in self.word_counts[c])
        self.total = {c: sum(self.word_counts[c].values()) for c in self.classes}
        return self

    def predict_proba(self, tokens, temperature=3.0):
        V = len(self.vocab)
        known = [w for w in tokens if w in self.vocab] or ["?"]
        scores = {}
        for c in self.classes:
            s = self.prior[c]
            for w in known:  # words the model has never seen are ignored
                s += math.log((self.word_counts[c][w] + 1) / (self.total[c] + V))
            # average per word x temperature: a long resume would otherwise make the
            # model 100% sure of one role; this gives a more readable spread
            scores[c] = s / len(known) * temperature
        # softmax: turn log-scores into probabilities that add up to 1
        top = max(scores.values())
        exp = {c: math.exp(v - top) for c, v in scores.items()}
        z = sum(exp.values())
        return sorted(((c, e / z) for c, e in exp.items()), key=lambda x: -x[1])


def _role_training_data():
    docs, labels = [], []
    for role, info in ROLES.items():
        for t in info["texts"]:
            docs.append(tokenize(t))
            labels.append(role)
        # the role's skills (with their aliases) also teach the model
        skill_words = []
        for skill in info["skills"]:
            aliases = next(g[skill] for g in SKILLS.values() if skill in g)
            skill_words += tokenize(skill + " " + " ".join(aliases))
        docs.append(skill_words * 2)
        labels.append(role)
    return docs, labels


_DOCS, _LABELS = _role_training_data()
ROLE_MODEL = NaiveBayes().fit(_DOCS, _LABELS)


def predict_role(text):
    """Return the top 3 (role, probability) guesses for a resume."""
    tokens = tokenize(text)
    # weight detected skills extra, since they are the strongest signal
    for s in extract_skills(text):
        tokens += tokenize(s) * 2
    return ROLE_MODEL.predict_proba(tokens)[:3]


# ==========================================================================
# 4. TF-IDF + cosine similarity
# ==========================================================================

def tfidf_vector(tokens, idf):
    tf = Counter(tokens)
    n = len(tokens) or 1
    return {w: (c / n) * idf.get(w, 1.0) for w, c in tf.items()}


def cosine(a, b):
    dot = sum(v * b.get(k, 0.0) for k, v in a.items())
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def similarity(text_a, text_b):
    """
    TF-IDF: a word is important if it appears often in THIS document (TF)
    but rarely in other documents (IDF). Cosine similarity then measures how
    close the two word-vectors point: 1 = same direction, 0 = nothing in common.
    """
    text_a = clean_for_keywords(text_a, drop_first_line=True)
    text_b = clean_for_keywords(text_b)
    a, b = tokenize(text_a), tokenize(text_b)
    corpus = _DOCS + [a, b]
    df = Counter(w for doc in corpus for w in set(doc))
    idf = {w: math.log((1 + len(corpus)) / (1 + d)) + 1 for w, d in df.items()}
    va, vb = tfidf_vector(a, idf), tfidf_vector(b, idf)
    # words that belong to a skill you already have (e.g. "sql" when you know MySQL) are not missing
    have = set(tokenize(" ".join(extract_skills(text_a))))
    names = {**surface_forms(text_b), **surface_forms(text_a)}
    common = sorted(set(va) & set(vb), key=lambda w: -(va[w] * vb[w]))
    missing = sorted(set(vb) - set(va) - have, key=lambda w: -vb[w])
    return cosine(va, vb), [names.get(w, w) for w in common[:15]], [names.get(w, w) for w in missing[:15]]


def top_keywords(text, n=15):
    text = clean_for_keywords(text, drop_first_line=True)
    names = surface_forms(text)
    tokens = tokenize(text)
    corpus = _DOCS + [tokens]
    df = Counter(w for doc in corpus for w in set(doc))
    idf = {w: math.log((1 + len(corpus)) / (1 + d)) + 1 for w, d in df.items()}
    vec = tfidf_vector(tokens, idf)
    return [names.get(w, w) for w, _ in sorted(vec.items(), key=lambda x: -x[1])[:n]]


# ==========================================================================
# 5. Rule-based checks
# ==========================================================================

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE = re.compile(r"(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}\b")
NUMBER = re.compile(r"\d+(?:\.\d+)?\s*(?:%|\+|x|k|percent|users|students|downloads|projects|members)?", re.I)


def detect_sections(text):
    found = set()
    lines = [l.strip().lower() for l in text.splitlines() if l.strip()]
    for name, keywords in SECTIONS.items():
        for line in lines:
            short = len(line.split()) <= 6          # headings are short lines
            if any(k in line for k in keywords) and (short or name in ("Education", "Contact")):
                found.add(name)
                break
    if EMAIL.search(text) or PHONE.search(text):
        found.add("Contact")
    return found


def contact_info(text):
    low = text.lower()
    return {
        "Email": bool(EMAIL.search(text)),
        "Phone": bool(PHONE.search(text)),
        "LinkedIn": "linkedin" in low,
        "GitHub": "github" in low,
    }


def impact_check(text):
    words = re.findall(r"[a-z]+", text.lower())
    verbs = sorted(set(w for w in words if w in ACTION_VERBS))
    bullets = [l for l in text.splitlines() if l.strip()]
    quantified = [l.strip() for l in bullets
                  if NUMBER.search(l) and any(v in l.lower() for v in ACTION_VERBS)]
    weak = [p for p in WEAK_PHRASES if re.search(r"\b" + re.escape(p) + r"\b", text.lower())]
    return verbs, quantified, weak


# ==========================================================================
# 6. Put it all together
# ==========================================================================

def analyze(resume_text, job_text="", target_role="Auto-detect"):
    resume_text = resume_text.strip()
    words = len(resume_text.split())
    skills = extract_skills(resume_text)
    roles = predict_role(resume_text)
    role = roles[0][0] if target_role == "Auto-detect" else target_role

    # what skills are we comparing against? the job description, else the role
    jd_skills = extract_skills(job_text) if job_text.strip() else set()
    if len(jd_skills) >= 3:
        needed, needed_from = jd_skills, "job description"
    else:
        needed, needed_from = set(ROLES[role]["skills"]), role
    matched = sorted(skills & needed)
    missing = sorted(needed - skills)

    # keyword similarity: with the job description, else with the role profile
    if job_text.strip():
        sim, common, missing_kw = similarity(resume_text, job_text)
    else:
        profile = " ".join(ROLES[role]["texts"]) + " " + " ".join(ROLES[role]["skills"])
        sim, common, missing_kw = similarity(resume_text, profile)

    sections = detect_sections(resume_text)
    contact = contact_info(resume_text)
    verbs, quantified, weak = impact_check(resume_text)

    # ---- sub-scores (each out of 100) ----
    s_sections = 100 * sum(SECTION_WEIGHTS[s] for s in sections) / sum(SECTION_WEIGHTS.values())
    s_skills = 100 * len(matched) / len(needed) if needed else 0
    s_match = min(100.0, sim * 200)          # cosine of 0.5 or more already means a strong match
    s_impact = max(0.0, min(60, len(verbs) * 7.5) + min(40, len(quantified) * 10) - 5 * len(weak))
    s_contact = 40 * contact["Email"] + 30 * contact["Phone"] + 15 * contact["LinkedIn"] + 15 * contact["GitHub"]
    if 250 <= words <= 900:
        s_length = 100.0
    elif words < 250:
        s_length = 100.0 * words / 250
    else:
        s_length = max(40.0, 100 - (words - 900) / 10)

    weights = {"Skills match": 25, "Keyword match": 25, "Sections": 20,
               "Impact & wording": 15, "Contact details": 10, "Length": 5}
    sub = {"Skills match": s_skills, "Keyword match": s_match, "Sections": s_sections,
           "Impact & wording": s_impact, "Contact details": s_contact, "Length": s_length}
    score = round(sum(sub[k] * w for k, w in weights.items()) / sum(weights.values()))

    if score >= 80:
        grade = "Excellent"
    elif score >= 65:
        grade = "Good"
    elif score >= 50:
        grade = "Average"
    else:
        grade = "Needs work"

    # ---- suggestions ----
    tips = []
    for s in ("Contact", "Education", "Skills", "Projects"):
        if s not in sections:
            tips.append(f"Add a clear '{s}' section; recruiters and ATS software look for it.")
    if "Experience / Internships" not in sections:
        tips.append("Add internships, freelance work, college clubs or volunteering under 'Experience'.")
    if "Summary / Objective" not in sections:
        tips.append("Start with a 2-line summary saying who you are and what role you want.")
    if "Certifications" not in sections:
        tips.append("List certifications or online courses (NPTEL, Coursera, Udemy) that back up your skills.")
    if missing:
        tips.append(f"Skills the {needed_from} asks for that are missing: {', '.join(missing[:8])}. "
                    "Add the ones you genuinely know, ideally inside a project.")
    if not contact["LinkedIn"]:
        tips.append("Add your LinkedIn profile URL.")
    if not contact["GitHub"]:
        tips.append("Add your GitHub profile so recruiters can see your code.")
    if len(verbs) < 5:
        tips.append("Start bullet points with action verbs such as Developed, Built, Designed, Improved, Led.")
    if len(quantified) < 2:
        tips.append("Add numbers to show impact, e.g. 'reduced load time by 40%' or 'used by 200 students'.")
    if weak:
        tips.append(f"Replace weak phrases ({', '.join(weak)}) with what you actually achieved.")
    if words < 250:
        tips.append(f"Your resume is short ({words} words). Describe your projects in more detail.")
    elif words > 900:
        tips.append(f"Your resume is long ({words} words). Keep it to 1 page as a student.")
    if job_text.strip() and missing_kw:
        tips.append("Use more words from the job description where true: " + ", ".join(missing_kw[:8]) + ".")
    if not tips:
        tips.append("Great resume! Tailor it slightly for each job you apply to.")

    return {
        "score": score, "grade": grade, "sub_scores": sub, "weights": weights,
        "roles": roles, "target_role": role, "skills": skills,
        "skills_by_category": group_by_category(skills),
        "needed_from": needed_from, "matched": matched, "missing": missing,
        "similarity": sim, "common_keywords": common, "missing_keywords": missing_kw,
        "sections": sections, "contact": contact, "action_verbs": verbs,
        "quantified": quantified, "weak_phrases": weak, "word_count": words,
        "keywords": top_keywords(resume_text), "suggestions": tips,
        "used_job_description": bool(job_text.strip()),
    }


def make_report(r):
    """Plain-text report used for the Report tab and the 'Save report' button."""
    L = []
    L.append("AI RESUME ANALYZER: REPORT")
    L.append("=" * 46)
    L.append(f"Overall ATS score : {r['score']}/100 ({r['grade']})")
    L.append(f"Word count        : {r['word_count']}")
    L.append("")
    L.append("Score breakdown")
    for k, v in r["sub_scores"].items():
        L.append(f"  {k:<18} {v:5.0f}/100   (weight {r['weights'][k]}%)")
    L.append("")
    L.append("Predicted job roles (Naive Bayes)")
    for role, p in r["roles"]:
        L.append(f"  {role:<30} {p * 100:5.1f}%")
    L.append(f"Compared against   : {r['needed_from']}")
    L.append(f"Keyword similarity : {r['similarity'] * 100:.1f}% (TF-IDF cosine)")
    L.append("")
    L.append("Skills found")
    for cat, items in r["skills_by_category"].items():
        L.append(f"  {cat}: {', '.join(items)}")
    L.append("Matched skills : " + (", ".join(r["matched"]) or "-"))
    L.append("Missing skills : " + (", ".join(r["missing"]) or "-"))
    L.append("")
    L.append("Sections found : " + ", ".join(sorted(r["sections"])))
    L.append("Contact        : " + ", ".join(k for k, v in r["contact"].items() if v))
    L.append("Action verbs   : " + (", ".join(r["action_verbs"]) or "-"))
    L.append(f"Lines with numbers/impact: {len(r['quantified'])}")
    L.append("")
    L.append("Suggestions")
    for i, t in enumerate(r["suggestions"], 1):
        L.append(f"  {i}. {t}")
    return "\n".join(L)
