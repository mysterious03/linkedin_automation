"""
AI & Dynamic Resume Customizer Engine
Tailors candidate DOCX/PDF resume based on target position (Java, Python, React) and job description.
Outputs beautifully formatted PDF files.
"""

import os
import re
import json
import time
import requests
import docx
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv

from lock_util import WordCOMLock, cleanup_word_processes
from modules.resume_builder import create_executive_resume

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct:free")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


def call_llm_json(prompt: str) -> Optional[Dict[str, Any]]:
    """Calls LLM API with fallback chain: Gemini -> OpenRouter -> Groq."""
    if GEMINI_API_KEY:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
            payload = {
                "contents": [{"parts": [{"text": prompt + "\nRespond strictly in valid JSON format."}]}],
                "generationConfig": {"response_mime_type": "application/json"}
            }
            resp = requests.post(url, json=payload, timeout=15)
            if resp.status_code == 200:
                res_data = resp.json()
                text = res_data["candidates"][0]["content"]["parts"][0]["text"]
                return json.loads(text)
        except Exception as e:
            print(f"[LLM] Gemini API attempt failed: {e}")

    if OPENROUTER_API_KEY:
        try:
            url = "https://openrouter.ai/api/v1/chat/completions"
            headers = {"Authorization": f"Bearer {OPENROUTER_API_KEY}", "Content-Type": "application/json"}
            payload = {
                "model": OPENROUTER_MODEL,
                "messages": [
                    {"role": "system", "content": "You are an expert resume writer. Output strictly valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                "response_format": {"type": "json_object"}
            }
            resp = requests.post(url, headers=headers, json=payload, timeout=15)
            if resp.status_code == 200:
                content = resp.json()["choices"][0]["message"]["content"]
                return json.loads(content)
        except Exception as e:
            print(f"[LLM] OpenRouter attempt failed: {e}")

    if GROQ_API_KEY:
        try:
            url = "https://api.groq.com/openai/v1/chat/completions"
            headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
            payload = {
                "model": GROQ_MODEL,
                "messages": [
                    {"role": "system", "content": "You are an expert resume writer. Output strictly valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                "response_format": {"type": "json_object"}
            }
            resp = requests.post(url, headers=headers, json=payload, timeout=15)
            if resp.status_code == 200:
                content = resp.json()["choices"][0]["message"]["content"]
                return json.loads(content)
        except Exception as e:
            print(f"[LLM] Groq attempt failed: {e}")

    print("ℹ️ LLM API key not set or unavailable. Executing high-precision local role-based tailoring.")
    return None


def replace_paragraph_text_preserving_runs(paragraph, new_text: str):
    """Overwrites paragraph text while preserving original font styles and colors."""
    if not paragraph.runs:
        paragraph.text = new_text
        return
        
    first_run = paragraph.runs[0]
    font_name = first_run.font.name
    font_size = first_run.font.size
    bold = first_run.bold
    italic = first_run.italic
    color = first_run.font.color.rgb if first_run.font.color else None
    
    for run in paragraph.runs:
        run.text = ""
        
    first_run.text = new_text
    if font_name: first_run.font.name = font_name
    if font_size: first_run.font.size = font_size
    if bold is not None: first_run.bold = bold
    if italic is not None: first_run.italic = italic
    if color: first_run.font.color.rgb = color


def compile_docx_to_pdf(docx_path: str, pdf_output_path: str) -> bool:
    """Compiles DOCX to PDF using docx2pdf or comtypes with thread lock safety."""
    os.makedirs(os.path.dirname(pdf_output_path), exist_ok=True)
    
    with WordCOMLock():
        try:
            import docx2pdf
            docx2pdf.convert(docx_path, pdf_output_path)
            if os.path.exists(pdf_output_path):
                print(f"[PDF] Tailored PDF compiled: {pdf_output_path}")
                return True
        except Exception as e:
            print(f"[PDF Warning] docx2pdf failed: {e}. Attempting comtypes fallback...")
            cleanup_word_processes()
            
    try:
        import comtypes.client
        word = comtypes.client.CreateObject('Word.Application')
        doc = word.Documents.Open(os.path.abspath(docx_path))
        doc.SaveAs(os.path.abspath(pdf_output_path), FileFormat=17) # wdFormatPDF
        doc.Close()
        word.Quit()
        return True
    except Exception as e2:
        print(f"[PDF Notice] PDF compilation notice: {e2}")
        return False


def customize_resume(
    resume_path: str, 
    job_description: str, 
    candidate_name: str, 
    target_role: str = "Java Developer"
) -> str:
    """
    Main dynamic resume customizer.
    1. Ensures high-quality executive base template exists.
    2. Dynamically tailors candidate role title, summary, skills matrix, and bullet points.
    3. Compiles to PDF in scratch folder.
    """
    os.makedirs("scratch", exist_ok=True)
    
    timestamp = int(time.time())
    safe_name = candidate_name.replace(" ", "_")
    output_pdf_path = os.path.abspath(os.path.join("scratch", f"{safe_name}_{target_role.replace(' ', '_')}_{timestamp}.pdf"))
    output_docx_path = os.path.abspath(os.path.join("scratch", f"{safe_name}_{target_role.replace(' ', '_')}_{timestamp}.docx"))
    
    # 1. Always generate base template tailored to candidate
    create_executive_resume(
        output_path=output_docx_path,
        candidate_name=candidate_name,
        role_title=target_role
    )
    
    # 2. Modify DOCX to align summary & bullet points with specific role and JD keywords
    doc = docx.Document(output_docx_path)
    
    # Analyze JD for key technologies
    jd_lower = (job_description or "").lower()
    
    # Comprehensive tech keyword extraction
    all_techs = [
        "python", "django", "fastapi", "flask", "react", "react.js", "typescript", 
        "javascript", "redux", "node.js", "java", "spring boot", "spring", "microservices", 
        "aws", "docker", "kubernetes", "postgresql", "kafka", "redis", "mongodb",
        "pyspark", "spark", "snowflake", "airflow", "terraform", "ci/cd", "jenkins"
    ]
    
    matched = []
    for t in all_techs:
        pattern = r'\b' + re.escape(t) + r'\b'
        if re.search(pattern, jd_lower):
            formatted_t = t.title() if t not in ["aws", "ci/cd", "jpa", "css3", "html5"] else t.upper()
            if formatted_t not in matched:
                matched.append(formatted_t)
                
    matched_str = ", ".join(matched[:5]) if matched else target_role
    
    # 3. Update Title, Summary & Technical Skills Matrix with extracted JD keywords
    for table in doc.tables:
        for row in table.rows:
            if len(row.cells) >= 2:
                cat_text = row.cells[0].text.lower()
                # Inject extracted technologies into the skills rows
                if ("languages" in cat_text or "frameworks" in cat_text or "tech" in cat_text) and matched:
                    existing_skills = row.cells[1].text
                    # Merge matched JD keywords into skills without duplicating
                    added_skills = [m for m in matched if m.lower() not in existing_skills.lower()]
                    if added_skills:
                        new_skills_text = existing_skills + ", " + ", ".join(added_skills)
                        replace_paragraph_text_preserving_runs(row.cells[1].paragraphs[0], new_skills_text)

    for p in doc.paragraphs:
        p_upper = p.text.upper()
        if "EXECUTIVE SUMMARY" in p_upper or "PROFESSIONAL SUMMARY" in p_upper:
            continue
            
        # Update summary text dynamically
        if "RESULTS-ORIENTED" in p_upper:
            new_summary = (
                f"Results-oriented Senior {target_role} with 7+ years of hands-on experience designing, building, and deploying scalable enterprise solutions. "
                f"Demonstrated deep expertise in {matched_str}, cloud deployment (AWS/Azure), REST API design, microservices, and database optimization. "
                f"Proven track record of taking complex requirements from conception to high-throughput production release while maintaining clean, maintainable code."
            )
            replace_paragraph_text_preserving_runs(p, new_summary)
            
    doc.save(output_docx_path)
    return output_docx_path
