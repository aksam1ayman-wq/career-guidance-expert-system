"""Knowledge Base: career paths, skill vocabulary, interest vocabulary and answer scales.

Knowledge representation
------------------------
* Every career is a plain dictionary (JSON serialisable) so it can be stored in SQLite and edited
  from the admin dashboard.
* Skills and personality answers are represented as *facts* (name -> value) by the inference engine.
  Numeric facts use a 1..5 scale. Interest facts are boolean and are named ``interest:<Name>``.
"""
from copy import deepcopy

# --------------------------------------------------------------------------- vocabulary
# Skills the user rates directly (1 = Beginner ... 5 = Expert).
ASSESSED_SKILLS = {
    "programming": "Programming",
    "mathematics": "Mathematics",
    "statistics": "Statistics",
    "data_analysis": "Data Analysis",
    "networking": "Networking",
    "cybersecurity": "Cybersecurity",
    "database_management": "Database Management",
    "graphic_design": "Graphic Design",
    "uiux_design": "UI/UX Design",
    "linux": "Linux",
    "cloud_computing": "Cloud Computing",
    "communication": "Communication",
    "business_analysis": "Business Analysis",
}

# Skills the engine derives with forward chaining (see rules.DERIVATION_RULES).
DERIVED_SKILLS = {
    "logical_thinking": "Logical Thinking",
    "problem_solving": "Problem Solving",
    "creativity": "Creativity",
    "analytical_thinking": "Analytical Thinking",
    "hardware_knowledge": "Hardware Knowledge",
    "marketing": "Marketing",
}

SKILL_LABELS = {**ASSESSED_SKILLS, **DERIVED_SKILLS}

SKILL_LEVELS = {1: "Beginner", 2: "Basic", 3: "Intermediate", 4: "Advanced", 5: "Expert"}

INTERESTS = [
    "Software Development", "Artificial Intelligence", "Data Science", "Cybersecurity",
    "Networking", "Graphic Design", "Mobile Applications", "Business", "Marketing",
    "Cloud Computing", "Problem Solving", "Research",
]

# Career-level interest names (as written in the specification) -> selectable interests that satisfy them.
INTEREST_ALIASES = {
    "Software Development": ["Software Development"],
    "Programming": ["Software Development", "Mobile Applications", "Artificial Intelligence"],
    "Problem Solving": ["Problem Solving"],
    "Data Science": ["Data Science"],
    "Research": ["Research"],
    "Data Analysis": ["Data Science", "Business", "Research"],
    "Cybersecurity": ["Cybersecurity"],
    "Networking": ["Networking"],
    "Artificial Intelligence": ["Artificial Intelligence"],
    "Graphic Design": ["Graphic Design"],
    "Creativity": ["Graphic Design", "Marketing"],
    "User Experience": ["Graphic Design", "Mobile Applications"],
    "Technology": ["Software Development", "Cloud Computing", "Networking", "Cybersecurity",
                   "Artificial Intelligence", "Mobile Applications"],
    "Infrastructure": ["Networking", "Cloud Computing"],
    "Marketing": ["Marketing"],
    "Business": ["Business"],
    "Social Media": ["Marketing"],
    "Mobile Applications": ["Mobile Applications"],
    "Cloud Computing": ["Cloud Computing"],
}

CATEGORIES = [
    "Software & Development", "Data & Analytics", "Security", "Artificial Intelligence",
    "Design & Creative", "Infrastructure & Cloud", "Marketing & Business",
]

# Answer scales: stored value -> (label, numeric fact value)
LIKERT3 = {"low": ("Not really", 1), "mid": ("Sometimes", 3), "high": ("Yes, definitely", 5)}
EDUCATION_LEVELS = {
    "high_school": ("High School", 0.25), "diploma": ("Diploma / Associate", 0.5),
    "bachelor": ("Bachelor's Degree", 0.75), "master": ("Master's Degree", 1.0), "phd": ("PhD", 1.0),
}
EXPERIENCE_LEVELS = {
    "none": ("No experience", 0.0), "beginner": ("Beginner (< 1 year)", 0.33),
    "intermediate": ("Intermediate (1-3 years)", 0.66), "experienced": ("Experienced (3+ years)", 1.0),
}
ACADEMIC_YEARS = ["First year", "Second year", "Third year", "Fourth year", "Fifth year or above", "Graduate"]
WORK_STYLES = {"independent": "Independently", "balanced": "A mix of both", "team": "In a team"}
PRACTICAL_THEORY = {"practical": "Practical work", "balanced": "A balance", "theoretical": "Theoretical work"}
ENVIRONMENTS = {"office": "Office", "remote": "Fully remote", "hybrid": "Hybrid", "startup": "Startup",
                "research": "Research lab / academia"}
REMOTE_INTEREST = {"yes": "Yes", "maybe": "Maybe", "no": "No"}
BALANCE = {"technical": "Mostly technical", "balanced": "Balanced", "creative": "Mostly creative"}

PERSONALITY_QUESTIONS = [
    ("complex_problems", "Do you enjoy solving complex problems?", LIKERT3),
    ("work_style", "Do you prefer working independently or in teams?", WORK_STYLES),
    ("learning_tech", "Are you comfortable learning new technologies?", LIKERT3),
    ("creative", "Do you enjoy creative activities?", LIKERT3),
    ("analytical", "Do you prefer analytical tasks?", LIKERT3),
    ("people", "Do you enjoy communicating with people?", LIKERT3),
    ("practical_theory", "Do you prefer practical or theoretical work?", PRACTICAL_THEORY),
]


def _roadmap(beginner, intermediate, advanced):
    return [
        {"level": "Beginner", "steps": beginner},
        {"level": "Intermediate", "steps": intermediate},
        {"level": "Advanced", "steps": advanced},
    ]


# --------------------------------------------------------------------------- careers
CAREERS = [
    {
        "id": "C1", "name": "Software Developer", "icon": "bi-code-slash",
        "category": "Software & Development",
        "description": "Designs, builds, tests and maintains software applications and services.",
        "required_skills": ["programming", "logical_thinking", "problem_solving", "database_management"],
        "min_skill_levels": {"programming": 4, "logical_thinking": 4, "problem_solving": 4, "database_management": 3},
        "related_interests": ["Software Development", "Programming", "Problem Solving"],
        "personality": {"complex_problems": 3, "learning_tech": 3, "analytical": 3,
                        "work_style": ["balanced", "team", "independent"], "practical_theory": ["practical", "balanced"]},
        "majors": ["computer", "software", "information", "it", "engineering", "informatics"],
        "environments": ["office", "hybrid", "remote", "startup"], "balance": "technical", "remote_friendly": True,
        "responsibilities": ["Translate requirements into working code", "Write automated tests and review code",
                             "Design data models and APIs", "Debug and improve existing systems"],
        "growth_skills": ["Software Architecture", "Version Control (Git)", "Testing and CI/CD"],
        "learning_recommendations": {
            "programming": "Build 3 projects in Python or Java and publish them on GitHub.",
            "logical_thinking": "Practise algorithms and data structures (LeetCode, HackerRank).",
            "problem_solving": "Solve one coding problem a day and review other solutions.",
            "database_management": "Learn SQL fundamentals and design a normalised schema.",
        },
        "courses": ["CS50x (Harvard, edX)", "The Odin Project", "Python for Everybody (Coursera)"],
        "job_roles": ["Junior Developer", "Backend Developer", "Full-Stack Developer", "QA Automation Engineer"],
        "progression": ["Junior Developer", "Software Developer", "Senior Developer", "Tech Lead / Architect"],
        "roadmap": _roadmap(
            ["Learn one language well (Python or Java)", "Learn Git and the command line", "Study basic data structures"],
            ["Build web or desktop apps with a framework", "Learn SQL and testing", "Contribute to an open-source project"],
            ["Study design patterns and architecture", "Learn CI/CD and cloud deployment", "Mentor others and lead features"]),
    },
    {
        "id": "C2", "name": "Data Analyst", "icon": "bi-bar-chart-line",
        "category": "Data & Analytics",
        "description": "Collects, cleans and interprets data to help organisations make evidence-based decisions.",
        "required_skills": ["statistics", "data_analysis", "mathematics", "database_management"],
        "min_skill_levels": {"statistics": 4, "data_analysis": 4, "mathematics": 3, "database_management": 3},
        "related_interests": ["Data Science", "Research", "Data Analysis"],
        "personality": {"analytical": 5, "complex_problems": 3, "learning_tech": 3,
                        "work_style": ["balanced", "independent", "team"], "practical_theory": ["balanced", "theoretical"]},
        "majors": ["statistic", "math", "data", "economic", "computer", "information", "science"],
        "environments": ["office", "hybrid", "remote", "research"], "balance": "technical", "remote_friendly": True,
        "responsibilities": ["Query and clean datasets", "Build dashboards and reports", "Run statistical analyses",
                             "Present findings to stakeholders"],
        "growth_skills": ["Data Visualisation", "Excel / Power BI / Tableau", "Python for Data (pandas)"],
        "learning_recommendations": {
            "statistics": "Study descriptive and inferential statistics (Khan Academy, Statistics with Python).",
            "data_analysis": "Practise with real datasets (Kaggle) using pandas and Excel.",
            "mathematics": "Refresh algebra, probability and linear algebra basics.",
            "database_management": "Learn SQL joins, aggregations and window functions.",
        },
        "courses": ["Google Data Analytics Certificate", "Kaggle Learn: Pandas and Data Visualization", "SQL for Data Science"],
        "job_roles": ["Junior Data Analyst", "BI Analyst", "Reporting Analyst", "Marketing Analyst"],
        "progression": ["Junior Analyst", "Data Analyst", "Senior Analyst", "Analytics Manager / Data Scientist"],
        "roadmap": _roadmap(
            ["Learn spreadsheets and basic statistics", "Learn SQL queries", "Practise charting simple data"],
            ["Learn Python pandas and a BI tool", "Complete 3 portfolio analyses", "Learn hypothesis testing"],
            ["Learn predictive modelling basics", "Automate reporting pipelines", "Lead analytics projects"]),
    },
    {
        "id": "C3", "name": "Cybersecurity Specialist", "icon": "bi-shield-lock",
        "category": "Security",
        "description": "Protects systems, networks and data by finding vulnerabilities and responding to threats.",
        "required_skills": ["networking", "cybersecurity", "linux", "problem_solving"],
        "min_skill_levels": {"networking": 4, "cybersecurity": 4, "linux": 3, "problem_solving": 4},
        "related_interests": ["Cybersecurity", "Networking", "Research"],
        "personality": {"complex_problems": 5, "analytical": 3, "learning_tech": 5,
                        "work_style": ["independent", "balanced", "team"], "practical_theory": ["practical", "balanced"]},
        "majors": ["security", "computer", "network", "information", "it", "engineering", "informatics"],
        "environments": ["office", "hybrid", "remote"], "balance": "technical", "remote_friendly": True,
        "responsibilities": ["Monitor systems for threats", "Run vulnerability assessments", "Respond to incidents",
                             "Harden systems and write security policies"],
        "growth_skills": ["Incident Response", "Penetration Testing", "Security Frameworks (ISO 27001, NIST)"],
        "learning_recommendations": {
            "networking": "Study TCP/IP, DNS and firewalls (Cisco Networking Basics).",
            "cybersecurity": "Work through TryHackMe or Hack The Box beginner paths.",
            "linux": "Practise Linux administration and shell scripting.",
            "problem_solving": "Play CTF competitions to build investigative thinking.",
        },
        "courses": ["CompTIA Security+", "TryHackMe Pre-Security path", "Google Cybersecurity Certificate"],
        "job_roles": ["SOC Analyst", "Security Analyst", "Penetration Tester", "Security Engineer"],
        "progression": ["SOC Analyst", "Security Specialist", "Security Engineer", "Security Architect / CISO"],
        "roadmap": _roadmap(
            ["Learn networking and Linux basics", "Understand common attacks (OWASP Top 10)", "Set up a home lab"],
            ["Earn Security+ or equivalent", "Practise on CTF platforms", "Learn SIEM tools"],
            ["Specialise (pentest, forensics, cloud security)", "Earn OSCP or CISSP", "Lead incident response"]),
    },
    {
        "id": "C4", "name": "AI Engineer", "icon": "bi-cpu",
        "category": "Artificial Intelligence",
        "description": "Builds and deploys intelligent systems, from classical models to modern machine learning services.",
        "required_skills": ["programming", "mathematics", "statistics", "data_analysis"],
        "min_skill_levels": {"programming": 4, "mathematics": 4, "statistics": 3, "data_analysis": 3},
        "related_interests": ["Artificial Intelligence", "Data Science", "Research"],
        "personality": {"complex_problems": 5, "analytical": 5, "learning_tech": 5,
                        "work_style": ["independent", "balanced", "team"], "practical_theory": ["theoretical", "balanced"]},
        "majors": ["computer", "artificial", "math", "statistic", "data", "engineering", "science"],
        "environments": ["office", "hybrid", "remote", "research", "startup"], "balance": "technical", "remote_friendly": True,
        "responsibilities": ["Prepare data and features", "Train and evaluate models", "Deploy models as services",
                             "Monitor model quality and fairness"],
        "growth_skills": ["Machine Learning Frameworks (scikit-learn, PyTorch)", "MLOps", "Linear Algebra and Calculus"],
        "learning_recommendations": {
            "programming": "Get fluent in Python and NumPy.",
            "mathematics": "Study linear algebra, calculus and probability.",
            "statistics": "Learn estimation, hypothesis testing and model evaluation.",
            "data_analysis": "Practise cleaning and exploring datasets with pandas.",
        },
        "courses": ["Machine Learning Specialization (Coursera)", "fast.ai Practical Deep Learning", "CS229 lecture notes"],
        "job_roles": ["ML Engineer", "AI Developer", "NLP Engineer", "Computer Vision Engineer"],
        "progression": ["Junior ML Engineer", "AI Engineer", "Senior AI Engineer", "ML Lead / Research Engineer"],
        "roadmap": _roadmap(
            ["Learn Python, NumPy and pandas", "Refresh linear algebra and probability", "Learn basic ML concepts"],
            ["Build models with scikit-learn", "Learn a deep learning framework", "Complete 3 end-to-end projects"],
            ["Learn MLOps and model serving", "Specialise (NLP, vision, reinforcement learning)", "Publish or lead AI products"]),
    },
    {
        "id": "C5", "name": "UI/UX Designer", "icon": "bi-palette",
        "category": "Design & Creative",
        "description": "Designs intuitive, attractive digital products based on user research and visual design principles.",
        "required_skills": ["graphic_design", "uiux_design", "creativity", "communication"],
        "min_skill_levels": {"graphic_design": 4, "uiux_design": 4, "creativity": 4, "communication": 3},
        "related_interests": ["Graphic Design", "Creativity", "User Experience"],
        "personality": {"creative": 5, "people": 3, "learning_tech": 3,
                        "work_style": ["team", "balanced"], "practical_theory": ["practical", "balanced"]},
        "majors": ["design", "art", "media", "multimedia", "computer", "human", "communication"],
        "environments": ["office", "hybrid", "remote", "startup"], "balance": "creative", "remote_friendly": True,
        "responsibilities": ["Research user needs", "Create wireframes and prototypes", "Design visual interfaces",
                             "Run usability tests and iterate"],
        "growth_skills": ["User Research", "Design Systems", "Prototyping (Figma)"],
        "learning_recommendations": {
            "graphic_design": "Study layout, colour and typography; recreate real interfaces.",
            "uiux_design": "Learn Figma and complete 2 end-to-end UX case studies.",
            "creativity": "Keep a design journal and do daily design challenges.",
            "communication": "Practise presenting design decisions to non-designers.",
        },
        "courses": ["Google UX Design Certificate", "Figma Learn", "Interaction Design Foundation courses"],
        "job_roles": ["UI Designer", "UX Researcher", "Product Designer", "Interaction Designer"],
        "progression": ["Junior Designer", "UI/UX Designer", "Senior Product Designer", "Design Lead / Head of Design"],
        "roadmap": _roadmap(
            ["Learn design principles", "Learn Figma basics", "Redesign an existing app screen"],
            ["Complete 2 UX case studies", "Learn user research methods", "Build a portfolio site"],
            ["Build and maintain a design system", "Lead design for a product", "Mentor junior designers"]),
    },
    {
        "id": "C6", "name": "Network Engineer", "icon": "bi-diagram-3",
        "category": "Infrastructure & Cloud",
        "description": "Plans, builds and maintains the networks that connect people, services and devices.",
        "required_skills": ["networking", "linux", "problem_solving", "hardware_knowledge"],
        "min_skill_levels": {"networking": 4, "linux": 3, "problem_solving": 3, "hardware_knowledge": 3},
        "related_interests": ["Networking", "Technology", "Infrastructure"],
        "personality": {"complex_problems": 3, "analytical": 3, "learning_tech": 3,
                        "work_style": ["balanced", "team", "independent"], "practical_theory": ["practical"]},
        "majors": ["network", "computer", "telecom", "communication", "electronic", "engineering", "information", "it"],
        "environments": ["office", "hybrid"], "balance": "technical", "remote_friendly": False,
        "responsibilities": ["Configure routers, switches and firewalls", "Monitor network performance",
                             "Troubleshoot connectivity incidents", "Document network topology"],
        "growth_skills": ["Routing and Switching (CCNA)", "Network Automation", "Wireless Networking"],
        "learning_recommendations": {
            "networking": "Prepare for CCNA: subnetting, routing, switching.",
            "linux": "Practise Linux networking tools (ip, tcpdump, iptables).",
            "problem_solving": "Practise troubleshooting labs in Packet Tracer or GNS3.",
            "hardware_knowledge": "Learn about servers, cabling and network hardware.",
        },
        "courses": ["Cisco CCNA", "CompTIA Network+", "Packet Tracer labs"],
        "job_roles": ["Network Administrator", "NOC Engineer", "Network Engineer", "Systems Engineer"],
        "progression": ["NOC Technician", "Network Engineer", "Senior Network Engineer", "Network Architect"],
        "roadmap": _roadmap(
            ["Learn the OSI model and IP addressing", "Practise subnetting", "Build a small lab in Packet Tracer"],
            ["Earn Network+ or CCNA", "Learn Linux networking", "Learn firewall and VPN configuration"],
            ["Learn network automation (Python, Ansible)", "Design enterprise networks", "Earn CCNP"]),
    },
    {
        "id": "C7", "name": "Digital Marketer", "icon": "bi-megaphone",
        "category": "Marketing & Business",
        "description": "Plans and runs online campaigns that grow audiences, engagement and sales.",
        "required_skills": ["communication", "creativity", "marketing", "analytical_thinking"],
        "min_skill_levels": {"communication": 4, "creativity": 3, "marketing": 4, "analytical_thinking": 3},
        "related_interests": ["Marketing", "Business", "Social Media"],
        "personality": {"people": 5, "creative": 3, "analytical": 3,
                        "work_style": ["team", "balanced"], "practical_theory": ["practical", "balanced"]},
        "majors": ["market", "business", "communication", "media", "commerce", "management", "advertis"],
        "environments": ["office", "hybrid", "remote", "startup"], "balance": "creative", "remote_friendly": True,
        "responsibilities": ["Plan content and campaigns", "Manage social media and ads", "Analyse campaign metrics",
                             "Optimise search and conversion"],
        "growth_skills": ["SEO", "Paid Advertising", "Content Strategy"],
        "learning_recommendations": {
            "communication": "Practise copywriting and public speaking.",
            "creativity": "Create content weekly and study successful campaigns.",
            "marketing": "Complete a digital marketing fundamentals course.",
            "analytical_thinking": "Learn Google Analytics and A/B testing.",
        },
        "courses": ["Google Digital Marketing & E-commerce Certificate", "HubSpot Academy", "Meta Blueprint"],
        "job_roles": ["Social Media Manager", "SEO Specialist", "Content Marketer", "Performance Marketer"],
        "progression": ["Marketing Assistant", "Digital Marketer", "Senior Marketer", "Marketing Manager / CMO"],
        "roadmap": _roadmap(
            ["Learn marketing basics and the funnel", "Start a personal content channel", "Learn basic SEO"],
            ["Run a small paid campaign", "Learn analytics tools", "Build a case-study portfolio"],
            ["Own a channel budget", "Build growth experiments", "Lead a marketing team"]),
    },
    {
        "id": "C8", "name": "Business Analyst", "icon": "bi-briefcase",
        "category": "Marketing & Business",
        "description": "Bridges business needs and technical teams by analysing processes and defining requirements.",
        "required_skills": ["business_analysis", "data_analysis", "communication", "problem_solving"],
        "min_skill_levels": {"business_analysis": 4, "data_analysis": 3, "communication": 4, "problem_solving": 3},
        "related_interests": ["Business", "Research", "Data Analysis"],
        "personality": {"analytical": 5, "people": 5, "complex_problems": 3,
                        "work_style": ["team", "balanced"], "practical_theory": ["practical", "balanced"]},
        "majors": ["business", "management", "information", "economic", "industrial", "commerce", "computer", "finance"],
        "environments": ["office", "hybrid", "remote"], "balance": "balanced", "remote_friendly": True,
        "responsibilities": ["Gather and document requirements", "Model business processes", "Analyse operational data",
                             "Coordinate between stakeholders and developers"],
        "growth_skills": ["Requirements Engineering", "Process Modelling (BPMN)", "Stakeholder Management"],
        "learning_recommendations": {
            "business_analysis": "Study BABOK basics and write sample requirement documents.",
            "data_analysis": "Learn Excel, SQL and a BI tool.",
            "communication": "Practise facilitating meetings and writing clear documents.",
            "problem_solving": "Practise root-cause analysis on real process problems.",
        },
        "courses": ["IIBA Entry Certificate in Business Analysis", "Coursera Business Analysis & Process Management", "SQL Basics"],
        "job_roles": ["Junior Business Analyst", "Systems Analyst", "Product Analyst", "Process Analyst"],
        "progression": ["Junior BA", "Business Analyst", "Senior BA", "Product Manager / BA Lead"],
        "roadmap": _roadmap(
            ["Learn business process basics", "Learn Excel and SQL", "Write sample user stories"],
            ["Learn BPMN and UML", "Work on a real requirements project", "Learn Agile and Scrum"],
            ["Earn CBAP or similar", "Lead discovery workshops", "Move into product ownership"]),
    },
    {
        "id": "C9", "name": "Mobile App Developer", "icon": "bi-phone",
        "category": "Software & Development",
        "description": "Builds applications for Android and iOS devices with attention to usability and performance.",
        "required_skills": ["programming", "logical_thinking", "problem_solving"],
        "min_skill_levels": {"programming": 4, "logical_thinking": 3, "problem_solving": 3},
        "related_interests": ["Mobile Applications", "Software Development"],
        "personality": {"learning_tech": 5, "creative": 3, "complex_problems": 3,
                        "work_style": ["balanced", "team", "independent"], "practical_theory": ["practical", "balanced"]},
        "majors": ["computer", "software", "information", "it", "engineering", "informatics", "mobile"],
        "environments": ["office", "hybrid", "remote", "startup"], "balance": "balanced", "remote_friendly": True,
        "responsibilities": ["Build screens and navigation", "Integrate APIs and local storage", "Optimise performance",
                             "Publish and maintain apps in app stores"],
        "growth_skills": ["Kotlin / Swift / Flutter", "Mobile UI Guidelines", "App Store Publishing"],
        "learning_recommendations": {
            "programming": "Learn Kotlin, Swift or Dart and build small apps.",
            "logical_thinking": "Practise algorithms and state management concepts.",
            "problem_solving": "Debug real app issues with the platform debugger.",
        },
        "courses": ["Android Basics with Kotlin (Google)", "Flutter & Dart Complete Guide", "100 Days of SwiftUI"],
        "job_roles": ["Android Developer", "iOS Developer", "Flutter Developer", "React Native Developer"],
        "progression": ["Junior Mobile Developer", "Mobile Developer", "Senior Mobile Developer", "Mobile Lead"],
        "roadmap": _roadmap(
            ["Learn a mobile language", "Build a to-do app", "Learn basic UI layouts"],
            ["Consume REST APIs", "Add local storage and authentication", "Publish a first app"],
            ["Learn architecture (MVVM)", "Optimise performance and testing", "Lead a mobile product"]),
    },
    {
        "id": "C10", "name": "Cloud Engineer", "icon": "bi-cloud-check",
        "category": "Infrastructure & Cloud",
        "description": "Designs, deploys and operates scalable infrastructure on cloud platforms.",
        "required_skills": ["networking", "linux", "cloud_computing", "programming"],
        "min_skill_levels": {"networking": 3, "linux": 4, "cloud_computing": 4, "programming": 3},
        "related_interests": ["Cloud Computing", "Infrastructure", "Technology"],
        "personality": {"learning_tech": 5, "complex_problems": 3, "analytical": 3,
                        "work_style": ["balanced", "team", "independent"], "practical_theory": ["practical", "balanced"]},
        "majors": ["computer", "cloud", "network", "information", "it", "engineering", "software", "informatics"],
        "environments": ["office", "hybrid", "remote", "startup"], "balance": "technical", "remote_friendly": True,
        "responsibilities": ["Provision cloud resources as code", "Automate deployments", "Monitor cost and reliability",
                             "Secure cloud environments"],
        "growth_skills": ["Infrastructure as Code (Terraform)", "Containers (Docker, Kubernetes)", "Cloud Security"],
        "learning_recommendations": {
            "networking": "Learn VPCs, subnets, load balancers and DNS.",
            "linux": "Practise Linux administration and shell scripting.",
            "cloud_computing": "Earn a cloud fundamentals certificate (AWS, Azure or GCP).",
            "programming": "Learn Python or Go for automation scripts.",
        },
        "courses": ["AWS Cloud Practitioner / Solutions Architect Associate", "Azure Fundamentals (AZ-900)", "Docker and Kubernetes basics"],
        "job_roles": ["Cloud Support Engineer", "DevOps Engineer", "Site Reliability Engineer", "Cloud Architect"],
        "progression": ["Cloud Support Associate", "Cloud Engineer", "Senior Cloud / DevOps Engineer", "Cloud Architect"],
        "roadmap": _roadmap(
            ["Learn Linux and networking basics", "Learn one cloud provider's core services", "Deploy a simple web app"],
            ["Learn Docker and CI/CD", "Learn Infrastructure as Code", "Earn an associate-level certificate"],
            ["Learn Kubernetes and observability", "Design multi-region architectures", "Lead platform engineering"]),
    },
]


def get_careers():
    """Return a deep copy of the built-in careers keyed by career id."""
    return {c["id"]: deepcopy(c) for c in CAREERS}


def skill_label(key):
    return SKILL_LABELS.get(key, key.replace("_", " ").title())
