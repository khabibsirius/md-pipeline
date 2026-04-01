# chunker.py
import re
from dataclasses import dataclass
from typing import List
from config import MAX_CHUNK


@dataclass
class Chunk:
    title: str
    text: str
    idx: int


HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.MULTILINE)


def split_markdown(md: str) -> List[Chunk]:
    matches = list(HEADING_RE.finditer(md))

    if not matches:
        # Split by size if no headings
        return split_by_size(md, "ROOT", 0)

    chunks = []

    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(md)

        text = md[start:end]
        title = m.group(2)

        # Split large chunks
        if len(text) > MAX_CHUNK:
            subchunks = split_by_size(text, title, len(chunks))
            chunks.extend(subchunks)
        else:
            chunks.append(Chunk(title=title, text=text, idx=len(chunks)))

    return chunks


def split_by_size(text: str, title: str, start_idx: int) -> List[Chunk]:
    """Split text into smaller chunks by paragraphs"""
    paragraphs = text.split('\n\n')
    chunks = []
    current_chunk = []
    current_size = 0

    for p in paragraphs:
        p_size = len(p)

        if current_size + p_size > MAX_CHUNK and current_chunk:
            # Save current chunk
            chunk_text = '\n\n'.join(current_chunk)
            chunks.append(Chunk(
                title=f"{title} (part {len(chunks) + 1})",
                text=chunk_text,
                idx=start_idx + len(chunks)
            ))
            current_chunk = [p]
            current_size = p_size
        else:
            current_chunk.append(p)
            current_size += p_size

    # Add last chunk
    if current_chunk:
        chunk_text = '\n\n'.join(current_chunk)
        chunks.append(Chunk(
            title=f"{title} (part {len(chunks) + 1})",
            text=chunk_text,
            idx=start_idx + len(chunks)
        ))

    return chunks