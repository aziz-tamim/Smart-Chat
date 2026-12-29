"""Document Q&A: text extraction, chunking and keyword (TF-IDF) retrieval.

Pure Python on purpose - no vector database or embedding model to download,
so it works offline and is easy to explain in a viva.
"""
import io
import math
import re
from collections import Counter

from .config import CHUNK_OVERLAP, CHUNK_SIZE, MAX_DOC_CHARS, TOP_K_CHUNKS

_STOP = set("a an the is are was were be to of and or in on for with as by at it this that "
            "from what which who how why when do does did can you i me my your about".split())


TEXT_EXT = (".txt", ".md", ".csv", ".json", ".py", ".js", ".html", ".css", ".java", ".c", ".cpp", ".sql", ".xml", ".yaml", ".yml")


class DocumentError(Exception):
    """Raised with a user-friendly message when a file cannot be read."""


def extract_text(filename: str, data: bytes) -> str:
    name = filename.lower()
    if name.endswith(".pdf"):
        try:
            from pypdf import PdfReader
        except ImportError as e:
            raise DocumentError("PDF support needs the 'pypdf' package (pip install pypdf).") from e
        try:
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted:
                raise DocumentError("This PDF is password-protected.")
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
        except DocumentError:
            raise
        except Exception as e:
            raise DocumentError(f"Could not read this PDF ({type(e).__name__}).") from e
    elif name.endswith(".docx"):
        try:
            import docx
            d = docx.Document(io.BytesIO(data))
            parts = [p.text for p in d.paragraphs]
            for table in d.tables:
                parts += [" | ".join(c.text.strip() for c in row.cells) for row in table.rows]
            text = "\n".join(parts)
        except ImportError as e:
            raise DocumentError("Word support needs the 'python-docx' package (pip install python-docx).") from e
        except Exception as e:
            raise DocumentError(f"Could not read this Word file ({type(e).__name__}).") from e
    elif name.endswith(TEXT_EXT):
        text = data.decode("utf-8", errors="replace")
    else:
        raise DocumentError("Unsupported file type. Please upload a PDF, Word, text, CSV or code file, or a picture.")
    text = text.strip()
    if not text:
        raise DocumentError("No readable text found (scanned PDFs need OCR, which is not supported).")
    return text[:MAX_DOC_CHARS]


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not text:
        return []
    if size <= overlap:
        raise ValueError("size must be larger than overlap")
    chunks, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):  # prefer to cut at a sentence/paragraph boundary
            cut = max(text.rfind("\n", start, end), text.rfind(". ", start, end))
            if cut > start + size // 2:
                end = cut + 1
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def _tokens(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in _STOP and len(w) > 1]


_OVERVIEW = re.compile(r"\b(?:summari[sz]e|summary|overview|key points?|main points?|main ideas?|outline|quiz|flashcards?|"
                      r"explain|this (?:document|file|pdf|paper|note|notes|text)|the (?:document|file|pdf|notes)|"
                      r"whole|entire|everything|tl;?dr)\b", re.I)


def _spread(entries: list[tuple[str, str]], k: int) -> list[tuple[str, str]]:
    """k chunks spread evenly through the document(s), in reading order."""
    if len(entries) <= k:
        return entries
    step = len(entries) / k
    return [entries[int(i * step)] for i in range(k)]


def retrieve(query: str, documents: dict[str, list[str]], k: int = TOP_K_CHUNKS) -> list[tuple[str, str]]:
    """Return up to k (filename, chunk) pairs ranked by TF-IDF relevance to the query.
    'Summarize this document' style questions (or questions that match nothing) get the document itself,
    spread evenly, so the model always sees what was attached."""
    entries = [(name, c) for name, chunks in documents.items() for c in chunks]
    if not entries:
        return []
    if _OVERVIEW.search(query):
        return _spread(entries, max(k, 8))
    q = set(_tokens(query))
    if not q:
        return _spread(entries, k)
    tokenised = [Counter(_tokens(c)) for _, c in entries]
    n = len(entries)
    df = {t: sum(1 for tc in tokenised if t in tc) for t in q}
    scored = []
    for (entry, tc) in zip(entries, tokenised):
        total = sum(tc.values()) or 1
        score = sum((tc[t] / total) * (math.log((n + 1) / (df[t] + 1)) + 1) for t in q if tc[t])
        if score > 0:
            scored.append((score, entry))
    scored.sort(key=lambda s: s[0], reverse=True)
    return [e for _, e in scored[:k]] or _spread(entries, k)
