"""
Client Configuration & Target Roles Definition
"""

CANDIDATE_ROLES = {
    "java_developer": {
        "primary_role": "Java Developer",
        "search_roles": ["Java Developer", "Java Full Stack Developer", "Backend Java Engineer"],
        "exclusion_keywords": ["hotlist", "fulltime", "available consultants", "bench", "marketing my consultant"],
        "domain_mismatches": ["qa", "testing", "devops", "salesforce", "recruiter", "account manager"]
    },
    "python_developer": {
        "primary_role": "Python Developer",
        "search_roles": ["Python Developer", "Python Backend Engineer", "Django Developer"],
        "exclusion_keywords": ["hotlist", "fulltime", "available consultants", "bench"],
        "domain_mismatches": ["qa", "recruiter", "salesforce"]
    },
    "react_developer": {
        "primary_role": "React Developer",
        "search_roles": ["React Developer", "Frontend Engineer", "UI Developer"],
        "exclusion_keywords": ["hotlist", "fulltime", "available consultants", "bench"],
        "domain_mismatches": ["backend java", "qa", "devops", "recruiter"]
    },
    "fullstack_developer": {
        "primary_role": "Full Stack Developer",
        "search_roles": ["Full Stack Developer", "Full Stack Engineer", "Java React Developer", "Python React Developer"],
        "exclusion_keywords": ["hotlist", "fulltime", "available consultants", "bench"],
        "domain_mismatches": ["qa", "recruiter", "salesforce"]
    },
    "data_engineer": {
        "primary_role": "Data Engineer",
        "search_roles": ["Data Engineer", "PySpark Developer", "ETL Developer", "Snowflake Engineer"],
        "exclusion_keywords": ["hotlist", "fulltime", "available consultants", "bench"],
        "domain_mismatches": ["qa", "recruiter", "web design"]
    },
    "devops_engineer": {
        "primary_role": "DevOps Engineer",
        "search_roles": ["DevOps Engineer", "Cloud Engineer", "SRE Engineer", "AWS Infrastructure Engineer"],
        "exclusion_keywords": ["hotlist", "fulltime", "available consultants", "bench"],
        "domain_mismatches": ["qa", "recruiter", "salesforce"]
    },
    "node_developer": {
        "primary_role": "Node.js Developer",
        "search_roles": ["Node.js Developer", "Backend Node Engineer", "JavaScript Backend Developer"],
        "exclusion_keywords": ["hotlist", "fulltime", "available consultants", "bench"],
        "domain_mismatches": ["qa", "recruiter", "salesforce"]
    }
}

CLIENTS = {
    "default_candidate": {
        "name": "Suriya Prakash",
        "email": "roccode562@gmail.com",
        "phone": "+1-555-019-2834",
        "linkedin": "https://www.linkedin.com/in/suriyaprakash",
        "location": "Dallas, TX",
        "relocation": "Yes",
        "work_auth": "C2C / US Citizen / Green Card / H1B",
        "availability": "Immediate",
        "experience": "7+ Years",
        "rate": "Negotiable",
        "primary_role_key": "java_developer",
        "resume_path": "clients/default_resume.docx"
    }
}

DEFAULT_CLIENT_KEY = "default_candidate"
