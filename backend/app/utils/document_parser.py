import io
from pypdf import PdfReader


def extract_text_from_upload(filename: str, content: bytes) -> str:
    """Best-effort text extraction. Production-grade OCR not required per
    assignment - this handles text-based PDFs, plain text, and .eml files."""
    lower = filename.lower()

    if lower.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(content))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        return text.strip()

    if lower.endswith((".txt", ".eml", ".msg")):
        try:
            return content.decode("utf-8").strip()
        except UnicodeDecodeError:
            return content.decode("latin-1", errors="ignore").strip()

    if lower.endswith(".docx"):
        from docx import Document
        doc = Document(io.BytesIO(content))
        return "\n".join(p.text for p in doc.paragraphs).strip()

    raise ValueError(f"Unsupported file type: {filename}")
