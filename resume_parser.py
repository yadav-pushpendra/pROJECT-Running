"""
resume_parser.py
-----------------
Extracts raw text from resumes in .pdf, .docx, or .txt format,
and pulls out basic contact information (name, email, phone)
using simple pattern matching.
"""

import os
import re
import docx
import pdfplumber


EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_PATTERN = re.compile(r"(\+?\d{1,3}[-.\s]?)?\(?\d{3,5}\)?[-.\s]?\d{3}[-.\s]?\d{3,4}")


def extract_text_from_pdf(filepath):
    text = ""
    with pdfplumber.open(filepath) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text


def extract_text_from_docx(filepath):
    document = docx.Document(filepath)
    return "\n".join(p.text for p in document.paragraphs)


def extract_text_from_txt(filepath):
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def extract_text(filepath):
    """Dispatch to the correct extractor based on file extension."""
    ext = os.path.splitext(filepath)[1].lower()
    if ext == ".pdf":
        return extract_text_from_pdf(filepath)
    elif ext == ".docx":
        return extract_text_from_docx(filepath)
    elif ext == ".txt":
        return extract_text_from_txt(filepath)
    else:
        raise ValueError(f"Unsupported resume format: {ext}")


def guess_name(text):
    """Very simple heuristic: assume the candidate's name is the first
    non-empty line of the resume that doesn't look like contact info."""
    for line in text.strip().split("\n"):
        line = line.strip()
        if line and "@" not in line and not re.search(r"\d{4,}", line) and len(line.split()) <= 5:
            return line
    return "Unknown Candidate"


def extract_contact_info(text):
    email_match = EMAIL_PATTERN.search(text)
    phone_match = PHONE_PATTERN.search(text)
    name = guess_name(text)
    return {
        "name": name,
        "email": email_match.group(0) if email_match else None,
        "phone": phone_match.group(0) if phone_match else None,
    }


def parse_resume(filepath):
    """Returns a dict with raw text plus basic contact info for one resume file."""
    raw_text = extract_text(filepath)
    contact = extract_contact_info(raw_text)
    return {
        "file": os.path.basename(filepath),
        "raw_text": raw_text,
        **contact,
    }


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        result = parse_resume(sys.argv[1])
        print(result)
