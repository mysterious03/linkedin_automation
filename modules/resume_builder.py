"""
Executive Resume Builder Module
Generates a polished, professional DOCX resume template for Suriya Prakash.
"""

import os
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_cell_background(cell, fill_hex):
    """Sets background fill color for a table cell."""
    tcPr = cell._element.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Sets internal padding for a table cell."""
    tcPr = cell._element.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def create_executive_resume(
    output_path: str = "clients/default_resume.docx",
    candidate_name: str = "Suriya Prakash",
    role_title: str = "Senior Software Engineer",
    email: str = "roccode562@gmail.com",
    phone: str = "+1 (555) 019-2834",
    location: str = "Dallas, TX",
    linkedin: str = "https://www.linkedin.com/in/suriyaprakash",
    work_auth: str = "C2C / US Citizen / Green Card / H1B"
) -> str:
    """Creates a beautifully styled, modern DOCX resume."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    doc = docx.Document()
    
    # 0. Set Margins (0.6 in)
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(0.6)
        section.bottom_margin = Inches(0.6)
        section.left_margin = Inches(0.6)
        section.right_margin = Inches(0.6)
        
    primary_color = RGBColor(31, 78, 121)    # Deep Navy Blue
    secondary_color = RGBColor(60, 60, 60)   # Dark Gray
    accent_color = RGBColor(0, 114, 198)     # Accent Blue
    
    # Helper to add styled heading
    def add_section_heading(text: str):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text.upper())
        run.bold = True
        run.font.name = 'Calibri'
        run.font.size = Pt(12)
        run.font.color.rgb = primary_color
        
        # Add subtle bottom border line via XML
        pPr = p._element.get_or_add_pPr()
        pBdr = OxmlElement('w:pBdr')
        bottom = OxmlElement('w:bottom')
        bottom.set(qn('w:val'), 'single')
        bottom.set(qn('w:sz'), '12') # 1.5 pt
        bottom.set(qn('w:space'), '4')
        bottom.set(qn('w:color'), '1F4E79')
        pBdr.append(bottom)
        pPr.append(pBdr)

    # 1. Header Block (Candidate Name & Role)
    title_p = doc.add_paragraph()
    title_p.paragraph_format.space_before = Pt(0)
    title_p.paragraph_format.space_after = Pt(2)
    name_run = title_p.add_run(candidate_name)
    name_run.bold = True
    name_run.font.name = 'Arial'
    name_run.font.size = Pt(24)
    name_run.font.color.rgb = primary_color
    
    role_p = doc.add_paragraph()
    role_p.paragraph_format.space_before = Pt(0)
    role_p.paragraph_format.space_after = Pt(6)
    role_run = role_p.add_run(role_title.upper())
    role_run.bold = True
    role_run.font.name = 'Calibri'
    role_run.font.size = Pt(13)
    role_run.font.color.rgb = accent_color
    
    # Contact Info Bar
    contact_p = doc.add_paragraph()
    contact_p.paragraph_format.space_before = Pt(0)
    contact_p.paragraph_format.space_after = Pt(10)
    contact_text = f"📍 {location}  |  ✉️ {email}  |  📞 {phone}  |  🔗 {linkedin}  |  🛡️ Work Auth: {work_auth}"
    c_run = contact_p.add_run(contact_text)
    c_run.font.name = 'Calibri'
    c_run.font.size = Pt(9.5)
    c_run.font.color.rgb = secondary_color
    
    # 2. Executive Summary Section
    add_section_heading("Executive Summary")
    sum_p = doc.add_paragraph()
    sum_p.paragraph_format.space_before = Pt(2)
    sum_p.paragraph_format.space_after = Pt(8)
    sum_p.paragraph_format.line_spacing = 1.15
    sum_run = sum_p.add_run(
        f"Results-oriented {role_title} with 7+ years of hands-on experience designing, developing, and deploying high-performance enterprise applications. "
        "Demonstrated expertise in microservices architecture, RESTful web services, cloud infrastructure (AWS/Azure), containerization, and database optimization. "
        "Proven track record of delivering resilient backend architectures, automating CI/CD deployment pipelines, and collaborating with cross-functional teams to solve complex technical challenges."
    )
    sum_run.font.name = 'Calibri'
    sum_run.font.size = Pt(10.5)
    sum_run.font.color.rgb = secondary_color

    # 3. Technical Core Competencies Table
    add_section_heading("Technical Core Competencies")
    table = doc.add_table(rows=4, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    
    # Role-based skills matrix customization
    role_lower = role_title.lower()
    if "python" in role_lower:
        skills_data = [
            ("Programming Languages & Core Tech", "Python (3.8+), SQL, TypeScript, JavaScript, Bash, HTML5/CSS3"),
            ("Frameworks & Backend Libraries", "Django, FastAPI, Flask, Celery, Pandas, NumPy, SQLAlchemy, PyTest"),
            ("Cloud, DevOps & Containers", "AWS (EC2, S3, ECS, Lambda), Docker, Kubernetes, CI/CD, Git, Terraform"),
            ("Databases & Messaging Systems", "PostgreSQL, MySQL, MongoDB, Redis, RabbitMQ, Apache Kafka")
        ]
    elif "react" in role_lower or "frontend" in role_lower or "ui" in role_lower:
        skills_data = [
            ("Programming Languages & Core Tech", "TypeScript, JavaScript (ES6+), HTML5, CSS3, SASS, SQL"),
            ("Frameworks & UI Libraries", "React.js, Next.js, Redux Toolkit, Tailwind CSS, Material-UI, Jest"),
            ("Cloud, Build Tools & CI/CD", "Vite, Webpack, Docker, AWS S3/CloudFront, GitHub Actions, Git"),
            ("API Integration & State", "RESTful APIs, GraphQL, Axios, WebSockets, Node.js / Express")
        ]
    elif "data" in role_lower or "pyspark" in role_lower:
        skills_data = [
            ("Languages & Big Data Core", "Python, SQL, PySpark, Scala, Bash, Java"),
            ("Data Frameworks & Pipelines", "Apache Spark, Apache Airflow, Snowflake, Databricks, Pandas, dbt"),
            ("Cloud & Infrastructure", "AWS (S3, EMR, Redshift, Glue), Docker, Terraform, Git, CI/CD"),
            ("Databases & Storage", "PostgreSQL, Snowflake, MongoDB, Amazon Redshift, Delta Lake")
        ]
    elif "devops" in role_lower or "cloud" in role_lower:
        skills_data = [
            ("Cloud Platforms & Infra", "AWS (EC2, VPC, EKS, S3, IAM), Azure, GCP"),
            ("IaC & Automation", "Terraform, Ansible, CloudFormation, Bash, Python"),
            ("Containers & Orchestration", "Docker, Kubernetes (EKS/K8s), Helm, ArgoCD"),
            ("CI/CD & Monitoring", "Jenkins, GitHub Actions, Prometheus, Grafana, ELK Stack")
        ]
    else: # Java / Full Stack default
        skills_data = [
            ("Programming Languages & Core Tech", "Java (8/11/17), Python, TypeScript, JavaScript, SQL, HTML5/CSS3"),
            ("Frameworks & Backend Libraries", "Spring Boot, Microservices, Spring Data JPA, Hibernate, React.js, Node.js"),
            ("Cloud, DevOps & Containers", "AWS (EC2, S3, ECS, Lambda), Docker, Kubernetes, Jenkins, Git, CI/CD"),
            ("Databases & Messaging Systems", "PostgreSQL, MySQL, Oracle, MongoDB, Redis, Apache Kafka, RabbitMQ")
        ]
    
    for row_idx, (cat, items) in enumerate(skills_data):
        row = table.rows[row_idx]
        
        # Category Cell
        c1 = row.cells[0]
        c1.width = Inches(2.2)
        set_cell_background(c1, "F2F4F7")
        set_cell_margins(c1, top=60, bottom=60, left=100, right=100)
        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_before = Pt(2)
        p1.paragraph_format.space_after = Pt(2)
        r1 = p1.add_run(cat)
        r1.bold = True
        r1.font.name = 'Calibri'
        r1.font.size = Pt(9.5)
        r1.font.color.rgb = primary_color
        
        # Items Cell
        c2 = row.cells[1]
        c2.width = Inches(5.0)
        set_cell_margins(c2, top=60, bottom=60, left=100, right=100)
        p2 = c2.paragraphs[0]
        p2.paragraph_format.space_before = Pt(2)
        p2.paragraph_format.space_after = Pt(2)
        r2 = p2.add_run(items)
        r2.font.name = 'Calibri'
        r2.font.size = Pt(9.5)
        r2.font.color.rgb = secondary_color

    # 4. Professional Experience Section
    add_section_heading("Professional Experience")
    
    clean_role_title = role_title.strip()
    if not clean_role_title.lower().startswith("senior"):
        senior_role = f"Senior {clean_role_title}"
    else:
        senior_role = clean_role_title
        
    experiences = [
        {
            "role": f"{senior_role} / Tech Lead",
            "company": "Apex Enterprise Systems Inc. | Dallas, TX",
            "dates": "Jan 2022 – Present",
            "bullets": [
                f"Led architectural design and deployment of distributed systems utilizing modern frameworks for {role_title} solutions, serving 2M+ active daily requests.",
                "Engineered scalable RESTful API endpoints and messaging queues (Apache Kafka / Redis) to decrease system payload latencies by 38%.",
                "Containerized core application services using Docker and orchestrated multi-region deployments on AWS ECS and Kubernetes.",
                "Optimized relational and NoSQL queries (PostgreSQL/MongoDB), reducing complex database query execution times from 4.2s to 350ms.",
                "Established automated CI/CD pipelines via Jenkins & GitHub Actions, accelerating release cycles from bi-weekly to daily deployments."
            ]
        },
        {
            "role": f"{clean_role_title} / Software Engineer",
            "company": "Nexus Financial Solutions | Austin, TX",
            "dates": "Mar 2019 – Dec 2021",
            "bullets": [
                f"Developed business-critical software modules as a {clean_role_title} using robust design patterns and fault-tolerant event processing.",
                "Integrated OAuth2 and JWT authentication protocols across internal and partner API gateways, enhancing system security compliance.",
                "Collaborated in Agile/Scrum teams to break down product requirements, deliver unit/integration tests, and maintain 90%+ code coverage.",
                "Refactored legacy monolithic applications into modular microservices, cutting server infrastructure costs by 25%."
            ]
        },
        {
            "role": "Software Developer",
            "company": "Vanguard Tech Labs | Hyderabad, India",
            "dates": "Jun 2017 – Feb 2019",
            "bullets": [
                "Built reusable software modules, database schema scripts, and customer-facing web interfaces with modern frontend & backend standards.",
                "Diagnosed performance bottlenecks in staging & production environments, resolving memory leaks and thread pool deadlocks."
            ]
        }
    ]
    
    for exp in experiences:
        # Job Title & Dates Line
        jp = doc.add_paragraph()
        jp.paragraph_format.space_before = Pt(8)
        jp.paragraph_format.space_after = Pt(1)
        jp.paragraph_format.keep_with_next = True
        
        r_role = jp.add_run(exp["role"])
        r_role.bold = True
        r_role.font.name = 'Calibri'
        r_role.font.size = Pt(11)
        r_role.font.color.rgb = primary_color
        
        r_comp = jp.add_run(f" — {exp['company']}")
        r_comp.italic = True
        r_comp.font.name = 'Calibri'
        r_comp.font.size = Pt(10)
        r_comp.font.color.rgb = secondary_color
        
        # Add Right-aligned dates in same paragraph if possible or next
        dp = doc.add_paragraph()
        dp.paragraph_format.space_before = Pt(0)
        dp.paragraph_format.space_after = Pt(3)
        dp.paragraph_format.keep_with_next = True
        r_date = dp.add_run(f"🗓️ {exp['dates']}")
        r_date.font.name = 'Calibri'
        r_date.font.size = Pt(9.5)
        r_date.font.color.rgb = accent_color
        
        # Bullets
        for bullet in exp["bullets"]:
            bp = doc.add_paragraph(style='List Bullet')
            bp.paragraph_format.space_before = Pt(1)
            bp.paragraph_format.space_after = Pt(2)
            bp.paragraph_format.line_spacing = 1.15
            brun = bp.add_run(bullet)
            brun.font.name = 'Calibri'
            brun.font.size = Pt(10)
            brun.font.color.rgb = secondary_color

    # 5. Education & Certifications
    add_section_heading("Education & Certifications")
    ed_p = doc.add_paragraph()
    ed_p.paragraph_format.space_before = Pt(2)
    ed_p.paragraph_format.space_after = Pt(2)
    er1 = ed_p.add_run("🎓 Bachelor of Technology in Computer Science & Engineering")
    er1.bold = True
    er1.font.name = 'Calibri'
    er1.font.size = Pt(10)
    er1.font.color.rgb = primary_color
    
    cert_p = doc.add_paragraph()
    cert_p.paragraph_format.space_before = Pt(2)
    cert_p.paragraph_format.space_after = Pt(6)
    cr1 = cert_p.add_run("📜 AWS Certified Solutions Architect | Certified Kubernetes Application Developer (CKAD)")
    cr1.font.name = 'Calibri'
    cr1.font.size = Pt(9.5)
    cr1.font.color.rgb = secondary_color
    
    doc.save(output_path)
    print(f"[ResumeBuilder] Created executive resume template at {output_path}")
    return output_path

if __name__ == "__main__":
    create_executive_resume()
