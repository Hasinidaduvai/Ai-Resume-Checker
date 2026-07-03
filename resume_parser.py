"""
Resume Parser — extracts plain text from uploaded resume files so they
can be fed straight into the Candidate Intelligence Engine (Phase 2).

Supports: .pdf, .docx, .txt

Design notes:
  - Uses `pypdf` for PDFs and `python-docx` for Word docs — both pure
    Python, no system dependencies (poppler/libreoffice), so this stays
    demo-friendly and installs cleanly with `pip install -r requirements.txt`.
  - Best-effort name guessing from the filename (used as a sane default
    candidate name in the bulk-upload UI, editable by the recruiter).
  - Never raises on a single bad file — bulk upload should degrade
    gracefully and report which files failed rather than blowing up
    the whole batch.
"""
import io
import os
import re

from pypdf import PdfReader
import docx


class ResumeParseError(Exception):
    """Raised when a resume file can't be parsed at all."""


def guess_name_from_filename(filename: str) -> str:
    """Turn 'john_doe_resume_2024.pdf' into 'John Doe'."""
    base = os.path.splitext(os.path.basename(filename))[0]
    # Normalize separators to spaces first so word-boundary matching
    # below works on 'john doe resume 2024' rather than one long
    # underscore-joined token (underscores count as \w, not \b).
    base = re.sub(r"[_\-\.]+", " ", base).strip()
    noise = r"\b(resume|cv|final|updated|copy|v\d+|\d{4})\b"
    base = re.sub(noise, "", base, flags=re.IGNORECASE)
    base = re.sub(r"\s+", " ", base).strip()
    if not base:
        return "Unnamed Candidate"
    return base.title()


def extract_text_from_pdf(file_bytes: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(file_bytes))
        pages = []
        for page in reader.pages:
            text = page.extract_text() or ""
            pages.append(text)
        text = "\n".join(pages).strip()
        if not text:
            raise ResumeParseError(
                "No extractable text found (this PDF may be a scanned image)."
            )
        return text
    except ResumeParseError:
        raise
    except Exception as e:
        raise ResumeParseError(f"Failed to read PDF: {e}") from e


def extract_text_from_docx(file_bytes: bytes) -> str:
    try:
        document = docx.Document(io.BytesIO(file_bytes))
        parts = [p.text for p in document.paragraphs if p.text.strip()]
        # Also pull text out of any tables (common in resume templates).
        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        parts.append(cell.text.strip())
        text = "\n".join(parts).strip()
        if not text:
            raise ResumeParseError("No extractable text found in this DOCX file.")
        return text
    except ResumeParseError:
        raise
    except Exception as e:
        raise ResumeParseError(f"Failed to read DOCX: {e}") from e


def extract_text_from_txt(file_bytes: bytes) -> str:
    for encoding in ("utf-8", "utf-16", "latin-1"):
        try:
            text = file_bytes.decode(encoding).strip()
            if text:
                return text
            raise ResumeParseError("File is empty.")
        except UnicodeDecodeError:
            continue
    raise ResumeParseError("Could not decode text file (unsupported encoding).")


def extract_text(filename: str, file_bytes: bytes) -> str:
    """Dispatch to the right extractor based on file extension."""
    ext = os.path.splitext(filename)[1].lower()
    if ext == ".pdf":
        return extract_text_from_pdf(file_bytes)
    elif ext == ".docx":
        return extract_text_from_docx(file_bytes)
    elif ext == ".doc":
        raise ResumeParseError(
            "Legacy .doc files aren't supported — please save as .docx or .pdf."
        )
    elif ext == ".txt":
        return extract_text_from_txt(file_bytes)
    else:
        raise ResumeParseError(f"Unsupported file type: {ext or '(no extension)'}")


def parse_resume_file(filename: str, file_bytes: bytes) -> dict:
    """
    Parse a single uploaded resume file.

    Returns a dict always (never raises), so bulk-upload callers can
    just check `success` and keep going:
      {
        "filename": str,
        "success": bool,
        "name": str | None,        # guessed candidate name
        "resume_text": str | None, # extracted text
        "error": str | None,
      }
    """
    try:
        text = extract_text(filename, file_bytes)
        return {
            "filename": filename,
            "success": True,
            "name": guess_name_from_filename(filename),
            "resume_text": text,
            "error": None,
        }
    except ResumeParseError as e:
        return {
            "filename": filename,
            "success": False,
            "name": guess_name_from_filename(filename),
            "resume_text": None,
            "error": str(e),
        }
    except Exception as e:  # belt-and-braces: never let one bad file crash a batch
        return {
            "filename": filename,
            "success": False,
            "name": guess_name_from_filename(filename),
            "resume_text": None,
            "error": f"Unexpected error: {e}",
        }


def parse_resume_files(files: list) -> list:
    """
    Parse a batch of uploaded files.
    `files` is a list of (filename, file_bytes) tuples.
    Returns a list of parse-result dicts, same order as input.
    """
    return [parse_resume_file(name, data) for name, data in files]
