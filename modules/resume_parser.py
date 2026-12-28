from pathlib import Path
import pymupdf
from docx import Document
import re

def extract_text_from_pdf(file_bytes: bytes) -> str:
    text_parts = []     
    with pymupdf.open(stream=file_bytes, filetype="pdf") as document:
        for page in document:
            text_parts.append(page.get_text())
    return "\n".join(text_parts).strip()

def extract_text_from_docx(file_bytes: bytes) -> str:
    import io
    document = Document(io.BytesIO(file_bytes))
    return "\n".join(p.text for p in document.paragraphs).strip()

def extract_resume_text(file_name: str, file_bytes: bytes) -> str:
    extension = Path(file_name).suffix.lower()
    if extension == ".pdf":
        return extract_text_from_pdf(file_bytes)
    if extension == ".docx":
        return extract_text_from_docx(file_bytes)
    if extension == ".txt":
        return file_bytes.decode("utf-8", errors="ignore").strip()
    raise ValueError("Unsupported file type. Use PDF, DOCX, or TXT.")

def get_resume_metadata(text: str) -> dict:
    words = text.split()
    word_count = len(words)
    char_count = len(text)
    
    sections = []
    known_headers = ["education", "experience", "work history", "skills", "projects", "certifications", "summary", "objective"]
    lowered = text.lower()
    for header in known_headers:
        if header in lowered:
            sections.append(header.title())
            
    return {
        "word_count": word_count,
        "char_count": char_count,
        "sections_found": sections,
        "is_short": word_count < 50
    }
