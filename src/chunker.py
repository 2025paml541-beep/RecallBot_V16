"""Own token-window chunker with overlap, counted with the project tokenizer.

KB documents are Markdown with a small front-matter block:

    ---
    doc_id: KB-POL-003
    title: Password and MFA policy
    version: 2026
    valid_from: 2026-01-01
    valid_to:
    status: current          # current | superseded
    ---
    # Heading ...
"""
import re
from dataclasses import asdict, dataclass
from pathlib import Path

import tokens


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    section: str
    version: str
    valid_from: str
    valid_to: str
    status: str
    chunk_size: int
    start_token: int
    n_tokens: int
    text: str

    def to_dict(self):
        return asdict(self)


def parse_doc(path: Path) -> tuple[dict, str]:
    raw = Path(path).read_text(encoding="utf-8")
    meta: dict = {}
    m = re.match(r"^---\n(.*?)\n---\n", raw, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                key, val = line.split(":", 1)
                meta[key.strip()] = val.split("#", 1)[0].strip()
        raw = raw[m.end():]
    return meta, raw


def _section_at(body: str, char_pos: int) -> str:
    heads = [(h.start(), h.group(1).strip()) for h in re.finditer(r"^#{1,3} (.+)$", body, re.M)]
    current = ""
    for pos, title in heads:
        if pos <= char_pos:
            current = title
        else:
            break
    return current


def chunk_text(body: str, size: int, overlap_ratio: float) -> list[tuple[int, list[int]]]:
    """Return (start_token, token_ids) windows. Stride = size - overlap."""
    if not 0 <= overlap_ratio < 1:
        raise ValueError("overlap_ratio must be in [0, 1)")
    ids = tokens.encode(body)
    overlap = int(round(size * overlap_ratio))
    stride = size - overlap
    out = []
    start = 0
    while start < len(ids):
        out.append((start, ids[start:start + size]))
        if start + size >= len(ids):
            break
        start += stride
    return out


def chunk_doc(path: Path, size: int, overlap_ratio: float) -> list[Chunk]:
    meta, body = parse_doc(path)
    doc_id = meta.get("doc_id", Path(path).stem)
    chunks = []
    for n, (start, ids) in enumerate(chunk_text(body, size, overlap_ratio)):
        text = tokens.decode(ids)
        char_pos = len(tokens.decode(tokens.encode(body)[:start]))
        chunks.append(Chunk(
            # version is part of the id: old and new editions share a doc_id
            chunk_id=f"{doc_id}@{meta.get('version', '')}#{size}-{n:02d}",
            doc_id=doc_id,
            title=meta.get("title", ""),
            section=_section_at(body, char_pos),
            version=meta.get("version", ""),
            valid_from=meta.get("valid_from", ""),
            valid_to=meta.get("valid_to", ""),
            status=meta.get("status", "current"),
            chunk_size=size,
            start_token=start,
            n_tokens=len(ids),
            text=text,
        ))
    return chunks


def chunk_kb(kb_dir: Path, size: int, overlap_ratio: float) -> list[Chunk]:
    out = []
    for p in sorted(Path(kb_dir).glob("*.md")):
        out.extend(chunk_doc(p, size, overlap_ratio))
    return out
