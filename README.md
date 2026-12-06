# 🤖 AI Resume Analyzer (Python + Tkinter)

A desktop app that reads a resume and acts like a mini ATS (Applicant Tracking System). It:
- gives the resume a **score out of 100**,
- **predicts which job role** it suits,
- finds **skills that are missing** for a target role or a pasted **job description**,
- gives **suggestions** to improve it.

It is built **only with Python's standard library and the `tkinter` module**. Nothing to `pip install`: the AI is written from scratch.

> Python project, B.Tech CSE (2nd year)

### 🔗 Live demo: https://debosmitajana55-droid.github.io/ai-resume-analyzer/
The web version runs the **same Python files** (`analyzer.py`, `knowledge.py`, `file_reader.py`) inside the browser using Pyodide (Python compiled to WebAssembly). Nothing you paste or upload leaves your computer. The submitted project is the Tkinter desktop app (`app.py`).

---

## ✨ Features

| Feature | What it does |
|---|---|
| 📂 Open resume | Reads **.txt**, **.docx** and **.pdf** files, or you can paste the text |
| 🎯 ATS score | Weighted score out of 100, with a grade (Excellent / Good / Average / Needs work) and an animated gauge |
| 🧠 Role prediction | A **Naive Bayes classifier** predicts the best-fit role, e.g. Web Developer, Data Analyst, ML Engineer, Android, Cloud/DevOps, Cyber Security, UI/UX, Software Developer |
| 🛠️ Skill extraction | Finds 75+ skills in 10 categories, understands aliases (`reactjs` = React, `sklearn` = Scikit-learn) and implied skills (knowing MySQL means you know SQL) |
| 📄 Job description match | Paste a JD. **TF-IDF + cosine similarity** measures how well the resume matches it, and lists missing skills and keywords |
| 📑 Section check | Contact, Summary, Education, Skills, Projects, Experience, Certifications, Achievements |
| ✍️ Writing check | Action verbs (Built, Designed…), lines with numbers (impact), weak phrases ("responsible for") |
| 💡 Suggestions | A personalised list of what to fix |
| 💾 Save report | Exports the full analysis as a `.txt` report |

---

## 🧠 How the AI works

```
resume text
   │
   ├─► 1. NLP preprocessing : lower-case → tokenize → remove stop words → stemming
   ├─► 2. Skill extraction  : match words against a skills knowledge base (with aliases)
   ├─► 3. Naive Bayes       : P(role | words) ∝ P(role) × Π P(word | role)  → best role
   ├─► 4. TF-IDF + cosine   : similarity between resume and job description (0–100%)
   ├─► 5. Rule checks       : sections, contact info, action verbs, numbers, length
   └─► 6. Weighted score    : combine everything into one ATS score
```

**1. NLP preprocessing.** The text is lower-cased and split into words. Common words ("the", "and") are removed. Words are reduced to a root form, so "developed" and "developing" both become "develop".

**2. Naive Bayes classifier** (`NaiveBayes` class in `analyzer.py`), written from scratch.
- It is trained on example sentences for each job role (the training data is in `knowledge.py`).
- For a resume, it adds up `log P(word | role)` for every word, using **Laplace smoothing** (+1) so an unseen word doesn't make the probability zero.
- A **softmax** then turns those scores into percentages.

**3. TF-IDF + cosine similarity.**
- **TF** (term frequency): how often a word appears in a document.
- **IDF** (inverse document frequency): how rare the word is across all documents. Rare words get more weight.
- Each document becomes a vector of TF × IDF values. The **cosine** of the angle between two vectors measures how similar they are: 1 means the same words, 0 means nothing in common.

**4. Score weights**

| Part | Weight |
|---|---|
| Skills match (needed skills you have) | 25% |
| Keyword match (TF-IDF similarity) | 25% |
| Sections present | 20% |
| Impact & wording (action verbs, numbers, no weak phrases) | 15% |
| Contact details (email, phone, LinkedIn, GitHub) | 10% |
| Length (250–900 words is ideal) | 5% |

---

## ▶️ How to run

1. Install **Python 3.10 or newer** from [python.org](https://www.python.org/downloads/). Tkinter comes with it.
2. Download this repository: green **Code** button → **Download ZIP** → extract it.
3. Open a terminal in the folder and run:
   ```bash
   python app.py
   ```
   On Mac, use `python3 app.py`.
4. Click **Load sample** and then **Sample JD**, then press **Analyze resume**.

---

## 📁 Project structure

```
ai-resume-analyzer/
├── app.py            # Tkinter GUI: window, buttons, tabs, score gauge (Canvas)
├── analyzer.py       # AI engine: NLP, Naive Bayes, TF-IDF, scoring, suggestions
├── knowledge.py      # skills + aliases, job roles + training data, word lists
├── file_reader.py    # reads .txt, .docx (zip + XML) and .pdf (zlib) files
├── index.html + web/ # live web version (GitHub Pages + Pyodide)
├── samples/
│   ├── sample_resume.txt
│   └── sample_job_description.txt
└── README.md
```

## 🖥️ Tkinter concepts used
`Tk` window · `ttk.Frame`, `ttk.Button`, `ttk.Combobox`, `ttk.Notebook` (tabs) · `ScrolledText` with **tags** for coloured text · `Canvas` for the score gauge (`create_arc`) and bar charts (`create_rectangle`) · `filedialog` (open/save) · `messagebox` · `root.after()` for the animation · `grid` and `pack` layouts · `ttk.Style` theming

## Python concepts used
Classes and objects · functions · modules · dictionaries, sets and lists · list/dict comprehensions · `collections.Counter` · regular expressions (`re`) · file handling · `zipfile`, `zlib`, `xml.etree` · exception handling · `math` (log, exp, sqrt)

## ⚠️ Limitations
- Scanned or photo PDFs contain no text, so they can't be read. Use .docx or .txt, or paste the text.
- The model is small and trained on short example texts. It's a learning project, not a real hiring tool.

## 🔮 Future scope
More roles and training data · a bar chart comparing several resumes · export to PDF · a grammar check
