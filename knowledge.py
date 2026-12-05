"""
knowledge.py: the "knowledge base" of the analyzer.

1. SKILLS:   skill name -> other ways people write it (aliases), grouped by category
2. ROLES:    job roles, the skills each role needs, and short example texts.
             The example texts are the TRAINING DATA for the Naive Bayes model.
3. Word lists: stop words, action verbs, weak phrases, section headings.
"""

# --------------------------------------------------------------------------
# 1. SKILLS (category -> {skill: [aliases]})
# --------------------------------------------------------------------------
SKILLS = {
    "Programming": {
        "Python": ["python", "python3"],
        "Java": ["java", "core java"],
        "C": ["c language", "c programming", "programming in c"],
        "C++": ["c++", "cpp"],
        "JavaScript": ["javascript", "js", "es6"],
        "TypeScript": ["typescript"],
        "Kotlin": ["kotlin"],
        "Go": ["golang"],
        "R": ["r programming", "r language"],
        "PHP": ["php"],
        "C#": ["c#", "csharp"],
    },
    "Web Development": {
        "HTML": ["html", "html5"],
        "CSS": ["css", "css3"],
        "React": ["react", "reactjs", "react.js"],
        "Angular": ["angular", "angularjs"],
        "Vue": ["vue", "vuejs", "vue.js"],
        "Node.js": ["node", "nodejs", "node.js"],
        "Express": ["express", "expressjs", "express.js"],
        "Django": ["django"],
        "Flask": ["flask"],
        "Bootstrap": ["bootstrap"],
        "Tailwind CSS": ["tailwind", "tailwindcss"],
        "REST API": ["rest api", "rest apis", "restful", "api development"],
        "Responsive Design": ["responsive design", "responsive web design", "mobile-friendly"],
    },
    "Data & AI": {
        "Machine Learning": ["machine learning", "ml"],
        "Deep Learning": ["deep learning", "neural networks", "neural network"],
        "NLP": ["nlp", "natural language processing"],
        "Computer Vision": ["computer vision", "opencv", "image processing"],
        "Pandas": ["pandas"],
        "NumPy": ["numpy"],
        "Scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
        "TensorFlow": ["tensorflow", "keras"],
        "PyTorch": ["pytorch", "torch"],
        "Statistics": ["statistics", "statistical analysis", "probability"],
        "Data Analysis": ["data analysis", "data analytics", "exploratory data analysis", "eda"],
        "Data Visualization": ["data visualization", "data visualisation", "matplotlib", "seaborn", "visualization"],
        "Power BI": ["power bi", "powerbi"],
        "Tableau": ["tableau"],
        "Excel": ["excel", "ms excel", "microsoft excel", "advanced excel"],
    },
    "Databases": {
        "SQL": ["sql"],
        "MySQL": ["mysql"],
        "PostgreSQL": ["postgresql", "postgres"],
        "MongoDB": ["mongodb", "mongo"],
        "Oracle": ["oracle", "pl/sql"],
        "SQLite": ["sqlite"],
        "Firebase": ["firebase", "firestore"],
        "DBMS": ["dbms", "database management", "database design", "normalization", "normalized", "3nf", "er diagram"],
    },
    "Cloud & DevOps": {
        "AWS": ["aws", "amazon web services", "ec2", "s3"],
        "Azure": ["azure", "microsoft azure"],
        "Google Cloud": ["gcp", "google cloud"],
        "Docker": ["docker", "containers"],
        "Kubernetes": ["kubernetes", "k8s"],
        "Linux": ["linux", "ubuntu", "unix", "shell scripting", "bash"],
        "CI/CD": ["ci/cd", "jenkins", "github actions", "continuous integration"],
        "Git": ["git", "github", "gitlab", "version control"],
    },
    "Mobile": {
        "Android": ["android", "android studio"],
        "Flutter": ["flutter", "dart"],
        "React Native": ["react native"],
        "iOS": ["ios", "swift"],
    },
    "Security & Networks": {
        "Networking": ["networking", "computer networks", "tcp/ip", "lan", "network administration"],
        "Cyber Security": ["cyber security", "cybersecurity", "information security", "network security"],
        "Ethical Hacking": ["ethical hacking", "penetration testing", "pentesting", "kali linux"],
        "Cryptography": ["cryptography", "encryption"],
    },
    "Design": {
        "Figma": ["figma"],
        "UI/UX": ["ui/ux", "ui design", "ux design", "user experience", "user interface", "wireframing", "prototyping"],
        "Adobe XD": ["adobe xd"],
        "Photoshop": ["photoshop", "adobe photoshop"],
        "Canva": ["canva"],
    },
    "CS Fundamentals": {
        "Data Structures": ["data structures", "dsa", "data structures and algorithms"],
        "Algorithms": ["algorithms", "algorithm design", "problem solving"],
        "OOP": ["oop", "oops", "object oriented programming", "object-oriented"],
        "Operating Systems": ["operating systems", "operating system"],
        "Software Testing": ["testing", "unit testing", "selenium", "software testing"],
    },
    "Soft Skills": {
        "Communication": ["communication", "presentation", "public speaking"],
        "Teamwork": ["teamwork", "team player", "collaboration", "team work"],
        "Leadership": ["leadership", "led a team", "team lead", "coordinator"],
        "Time Management": ["time management", "deadlines"],
        "Problem Solving": ["problem-solving", "analytical thinking", "critical thinking"],
    },
}

# Knowing one skill implies knowing a more general one
# (if you use MySQL, you know SQL; if you use React, you know JavaScript)
IMPLIES = {
    "MySQL": ["SQL", "DBMS"], "PostgreSQL": ["SQL", "DBMS"], "SQLite": ["SQL"], "Oracle": ["SQL"],
    "MongoDB": ["DBMS"], "React": ["JavaScript"], "Angular": ["JavaScript"], "Vue": ["JavaScript"],
    "Node.js": ["JavaScript"], "Express": ["Node.js", "JavaScript"], "TypeScript": ["JavaScript"],
    "Django": ["Python"], "Flask": ["Python"], "Pandas": ["Python", "Data Analysis"],
    "NumPy": ["Python"], "Scikit-learn": ["Machine Learning", "Python"],
    "TensorFlow": ["Deep Learning", "Machine Learning"], "PyTorch": ["Deep Learning", "Machine Learning"],
    "Deep Learning": ["Machine Learning"], "Kubernetes": ["Docker"], "Flutter": [],
    "Power BI": ["Data Visualization"], "Tableau": ["Data Visualization"],
    "Ethical Hacking": ["Cyber Security"], "Adobe XD": ["UI/UX"], "Figma": ["UI/UX"],
}

# --------------------------------------------------------------------------
# 2. JOB ROLES: required skills + training sentences for Naive Bayes
# --------------------------------------------------------------------------
ROLES = {
    "Web Developer": {
        "skills": ["HTML", "CSS", "JavaScript", "React", "Node.js", "Express", "REST API",
                   "Responsive Design", "Git", "SQL", "Bootstrap"],
        "texts": [
            "built responsive websites using html css javascript and react frontend",
            "developed full stack web application with node express and mongodb rest api",
            "created portfolio website hosted on github pages with responsive design",
            "frontend developer react components state management ui web pages browser",
            "web development landing pages forms javascript dom bootstrap tailwind",
        ],
    },
    "Software Developer": {
        "skills": ["Java", "C++", "Python", "Data Structures", "Algorithms", "OOP", "Git",
                   "SQL", "Operating Systems", "Software Testing"],
        "texts": [
            "software engineer data structures algorithms object oriented programming java c++",
            "solved 300 problems on leetcode codechef competitive programming dsa",
            "developed desktop application in java with oop design patterns and unit testing",
            "backend services api design operating systems multithreading software development",
            "coding problem solving c++ stl java collections git version control",
        ],
    },
    "Data Analyst": {
        "skills": ["SQL", "Excel", "Power BI", "Tableau", "Python", "Pandas",
                   "Data Analysis", "Data Visualization", "Statistics"],
        "texts": [
            "analysed sales data using excel pivot tables and built power bi dashboard",
            "sql queries to extract business insights reports kpi dashboards tableau",
            "data cleaning with pandas exploratory data analysis visualization matplotlib",
            "created interactive dashboards for management reporting trends metrics",
            "business analytics excel vlookup charts statistics data driven decisions",
        ],
    },
    "Data Scientist / ML Engineer": {
        "skills": ["Python", "Machine Learning", "Deep Learning", "Pandas", "NumPy",
                   "Scikit-learn", "TensorFlow", "Statistics", "NLP", "SQL"],
        "texts": [
            "trained machine learning models classification regression using scikit-learn",
            "deep learning neural network with tensorflow keras image classification cnn",
            "nlp sentiment analysis text classification model accuracy 92 percent",
            "feature engineering model evaluation pandas numpy prediction dataset",
            "built recommendation system using machine learning python jupyter notebook",
        ],
    },
    "Android / Mobile Developer": {
        "skills": ["Android", "Kotlin", "Java", "Flutter", "Firebase", "REST API", "Git", "SQLite"],
        "texts": [
            "developed android app in kotlin with firebase authentication and room database",
            "flutter mobile application published on play store with 1000 downloads",
            "mobile app development android studio java xml layouts recyclerview",
            "cross platform app react native flutter dart api integration",
            "built android application with sqlite local storage and push notifications",
        ],
    },
    "Cloud / DevOps Engineer": {
        "skills": ["AWS", "Azure", "Docker", "Kubernetes", "Linux", "CI/CD", "Git", "Python", "Networking"],
        "texts": [
            "deployed applications on aws ec2 s3 using docker containers",
            "set up ci/cd pipeline with jenkins github actions automated deployment",
            "linux server administration shell scripting bash automation",
            "kubernetes cluster container orchestration cloud infrastructure monitoring",
            "devops cloud computing azure virtual machines networking",
        ],
    },
    "Cyber Security Analyst": {
        "skills": ["Cyber Security", "Networking", "Linux", "Ethical Hacking", "Cryptography", "Python"],
        "texts": [
            "network security vulnerability assessment penetration testing kali linux",
            "ethical hacking capture the flag ctf web security owasp",
            "configured firewall lan networking tcp/ip packet analysis wireshark",
            "information security cryptography encryption incident response",
            "security analyst threat detection logs monitoring siem",
        ],
    },
    "UI/UX Designer": {
        "skills": ["Figma", "UI/UX", "Adobe XD", "Photoshop", "HTML", "CSS", "Canva", "Communication"],
        "texts": [
            "designed mobile app screens in figma wireframes prototypes user research",
            "ui ux design user experience usability testing personas",
            "created visual designs posters with photoshop canva adobe xd",
            "design system typography color palette user interface layouts",
            "redesigned website user flows improved user experience",
        ],
    },
}

# --------------------------------------------------------------------------
# 3. Word lists
# --------------------------------------------------------------------------
STOP_WORDS = set("""
a about above after again against all am an and any are as at be because been before being below
between both but by can could did do does doing down during each few for from further had has have
having he her here hers herself him himself his how i if in into is it its itself just me more most
my myself no nor not now of off on once only or other our ours ourselves out over own same she should
so some such than that the their theirs them themselves then there these they this those through to
too under until up very was we were what when where which while who whom why will with you your yours
yourself yourselves also using used use etc via per within across well good able new one two three
basic plus month months understand understanding write writing looking join knowledge familiarity
requirements responsibilities responsibility preferred required strong must like work working com www
http https example clean
""".split())

ACTION_VERBS = set("""
achieved analysed analyzed architected automated built collaborated completed configured conducted
contributed coordinated created debugged decreased delivered deployed designed developed engineered
enhanced established evaluated executed implemented improved increased initiated integrated launched
led managed mentored migrated optimized optimised organized organised planned presented published
reduced refactored researched resolved scaled secured simplified solved streamlined tested trained
volunteered won wrote
""".split())

WEAK_PHRASES = [
    "responsible for", "worked on", "helped with", "duties included", "involved in",
    "hard working", "hardworking", "go-getter", "team player", "various", "etc",
]

# heading keywords used to detect resume sections
SECTIONS = {
    "Contact": ["email", "phone", "mobile", "linkedin", "contact"],
    "Summary / Objective": ["summary", "objective", "profile", "about me", "career objective"],
    "Education": ["education", "academic", "qualification", "b.tech", "btech", "university", "college", "cgpa", "diploma"],
    "Skills": ["skills", "technical skills", "technologies", "tools", "tech stack"],
    "Projects": ["projects", "project", "academic projects", "personal projects"],
    "Experience / Internships": ["experience", "internship", "intern", "work history", "employment"],
    "Certifications": ["certification", "certifications", "certificate", "courses", "coursera", "udemy", "nptel"],
    "Achievements": ["achievements", "awards", "accomplishments", "hackathon", "won", "rank"],
}

# how important each section is for a student resume (used in the score)
SECTION_WEIGHTS = {
    "Contact": 3, "Education": 3, "Skills": 3, "Projects": 3,
    "Experience / Internships": 2, "Summary / Objective": 1,
    "Certifications": 1, "Achievements": 1,
}
