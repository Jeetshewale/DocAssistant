from dataclasses import dataclass

from docassist.documents.parsers import Page


@dataclass
class Chunk:
    page: int
    index: int
    text: str


def chunk_pages(pages: list[Page], size: int = 800, overlap: int = 100) -> list[Chunk]:
    if size <= 0:
        raise ValueError("size must be positive")
    if overlap < 0 or overlap >= size:
        raise ValueError("overlap must be >= 0 and smaller than size")

    step = size - overlap
    chunks: list[Chunk] = []
    index = 0
    for page in pages:
        text = page.text
        start = 0
        while start < len(text):
            piece = text[start : start + size].strip()
            if piece:
                chunks.append(Chunk(page=page.number, index=index, text=piece))
                index += 1
            if start + size >= len(text):
                break
            start += step
    return chunks
