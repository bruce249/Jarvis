"""
Jarvis — Document Reader
Extracts text from PDFs/documents, chunks it, and sends to NVIDIA NIM for summarisation.
"""
import logging
from pathlib import Path

import config

logger = logging.getLogger("jarvis.docreader")


class DocumentReader:
    """Read, chunk, and summarise documents via the cloud."""

    def __init__(self, nvidia_client):
        self._nvidia = nvidia_client

    @staticmethod
    def extract_text(path: str) -> str:
        """
        Extract full text from a PDF or supported document.
        Uses PyMuPDF (fitz).
        """
        import fitz  # pymupdf

        doc = fitz.open(path)
        pages = []
        for page in doc:
            pages.append(page.get_text())
        doc.close()
        text = "\n".join(pages)
        logger.info("Extracted %d chars from %s (%d pages)", len(text), path, len(pages))
        return text

    @staticmethod
    def chunk_text(text: str, max_chars: int | None = None, overlap: int | None = None) -> list[str]:
        """
        Split *text* into overlapping chunks.
        """
        max_chars = max_chars or config.DOC_CHUNK_MAX_CHARS
        overlap = overlap or config.DOC_CHUNK_OVERLAP

        chunks: list[str] = []
        start = 0
        while start < len(text):
            end = start + max_chars
            chunks.append(text[start:end])
            start = end - overlap
        logger.info("Split text into %d chunks (max %d chars each)", len(chunks), max_chars)
        return chunks

    def summarise(self, path: str, query: str = "Summarise this document.") -> str:
        """
        End-to-end pipeline: extract → chunk → cloud summarise → merge.
        """
        file_path = Path(path)
        if not file_path.exists():
            return f"⚠️ File not found: {path}"

        text = self.extract_text(str(file_path))
        if not text.strip():
            return "⚠️ No text could be extracted from the document."

        chunks = self.chunk_text(text)

        if len(chunks) == 1:
            # Short document — single call
            return self._nvidia.chat([
                {"role": "system", "content": "You are a document analysis assistant."},
                {"role": "user", "content": f"{query}\n\n---\n{chunks[0]}"},
            ])

        # Multi-chunk: summarise each, then merge
        summaries = []
        for i, chunk in enumerate(chunks):
            logger.info("Summarising chunk %d / %d …", i + 1, len(chunks))
            s = self._nvidia.chat([
                {"role": "system", "content": "You are a document analysis assistant. Summarise the following text concisely."},
                {"role": "user", "content": f"{query}\n\n---\n{chunk}"},
            ], max_tokens=512)
            summaries.append(s)

        # Merge summaries
        combined = "\n\n".join(f"[Part {i+1}] {s}" for i, s in enumerate(summaries))
        final = self._nvidia.chat([
            {"role": "system", "content": "You are a document analysis assistant."},
            {"role": "user", "content": (
                f"The following are partial summaries of a document. "
                f"Produce a single coherent summary that answers: {query}\n\n{combined}"
            )},
        ])
        return final
