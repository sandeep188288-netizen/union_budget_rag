"""Table-aware, metadata-rich chunker for parsed Union Budget 2026-27 JSONL pages."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

from langchain_text_splitters import RecursiveCharacterTextSplitter
from rich.console import Console
from rich.table import Table

from src.config import (
    BUDGET_DOCUMENTS,
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    PROCESSED_DATA_DIR,
)

# BGE-small-en-v1.5 has a 512-token limit; dense numeric tables tokenize at ~2.5-3.0 chars/token.
MAX_TABLE_CHARS = 1400
CHUNKS_OUTPUT_PATH = PROCESSED_DATA_DIR / "chunks.jsonl"
SEP_ROW_RE = re.compile(r"^\|(?:\s*:?-{3,}:?\s*\|)+$")


def _split_blocks(text: str) -> list[tuple[str, str]]:
    """Split page text into ordered ('prose' | 'table' | 'chart', content) blocks."""
    lines = text.splitlines()
    blocks: list[tuple[str, str]] = []
    prose_buf: list[str] = []
    i = 0

    def flush_prose() -> None:
        content = "\n".join(prose_buf).strip()
        if content:
            blocks.append(("prose", content))
        prose_buf.clear()

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Detect Markdown pipe table
        if stripped.startswith("|"):
            start = i
            while i < len(lines) and lines[i].strip().startswith("|"):
                i += 1
            tbl_lines = lines[start:i]
            if len(tbl_lines) >= 2 and any(SEP_ROW_RE.match(ln.strip()) for ln in tbl_lines[:3]):
                flush_prose()
                blocks.append(("table", "\n".join(tbl_lines)))
            else:
                prose_buf.extend(tbl_lines)
            continue

        # Detect PyMuPDF4LLM picture/chart text block
        if stripped == "<!-- Start of picture text -->":
            flush_prose()
            chart_lines = [line]
            i += 1
            while i < len(lines):
                chart_lines.append(lines[i])
                if lines[i].strip() == "<!-- End of picture text -->":
                    i += 1
                    break
                i += 1
            blocks.append(("chart", "\n".join(chart_lines)))
            continue

        prose_buf.append(line)
        i += 1

    flush_prose()
    return blocks


def _split_oversized_table(table_md: str, context_prefix: str = "", max_chars: int = MAX_TABLE_CHARS) -> list[str]:
    """Split an oversized Markdown table by complete rows, repeating header + separator."""
    lines = [ln for ln in table_md.splitlines() if ln.strip()]
    if len(lines) <= 2:
        full = f"{context_prefix}\n{table_md}".strip() if context_prefix else table_md
        return [full]

    header_lines = lines[:2]  # Header row + |---|---| separator
    header_block = "\n".join(header_lines)
    prefix_block = f"{context_prefix}\n{header_block}".strip() if context_prefix else header_block

    chunks: list[str] = []
    current_rows: list[str] = []
    current_len = len(prefix_block)

    for row in lines[2:]:
        row_len = len(row) + 1
        if current_rows and (current_len + row_len > max_chars):
            chunks.append(prefix_block + "\n" + "\n".join(current_rows))
            current_rows = [row]
            current_len = len(prefix_block) + row_len
        else:
            current_rows.append(row)
            current_len += row_len

    if current_rows:
        chunks.append(prefix_block + "\n" + "\n".join(current_rows))
    elif not chunks:
        chunks.append(prefix_block)

    return chunks


def _split_chart_block(chart_text: str, context_prefix: str = "", max_chars: int = MAX_TABLE_CHARS) -> list[str]:
    """Keep chart/picture text intact, or split by complete lines if oversized."""
    full = f"{context_prefix}\n{chart_text}".strip() if context_prefix else chart_text
    if len(full) <= max_chars:
        return [full]

    lines = full.splitlines()
    title_line = context_prefix or ""
    chunks: list[str] = []
    buf: list[str] = []
    cur_len = len(title_line)

    for ln in lines:
        if buf and cur_len + len(ln) + 1 > max_chars:
            chunks.append("\n".join(buf))
            buf = [title_line, ln] if title_line else [ln]
            cur_len = sum(len(x) + 1 for x in buf)
        else:
            buf.append(ln)
            cur_len += len(ln) + 1
    if buf:
        chunks.append("\n".join(buf))
    return chunks


def _extract_unit_context(prose_text: str) -> str:
    """Grab the last short heading/unit line from preceding prose to anchor a table/chart."""
    lines = [ln.strip() for ln in prose_text.splitlines() if ln.strip()]
    if not lines:
        return ""
    last = lines[-1]
    if len(last) <= 140:
        return last
    return ""


def chunk_all(
    processed_dir: Path = PROCESSED_DATA_DIR,
    output_path: Path = CHUNKS_OUTPUT_PATH,
) -> list[dict]:
    """Chunk all parsed JSONL pages into data/processed/chunks.jsonl."""
    prose_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    all_chunks: list[dict] = []

    for doc_spec in BUDGET_DOCUMENTS:
        jsonl_path = processed_dir / f"{doc_spec.doc_type}.jsonl"
        if not jsonl_path.exists():
            raise FileNotFoundError(f"Missing parsed JSONL: {jsonl_path}. Run A2.1 parser first.")

        with jsonl_path.open("r", encoding="utf-8") as f:
            for line in f:
                page_rec = json.loads(line)
                page_text = (page_rec.get("text") or "").strip()
                if not page_text:
                    continue

                meta = page_rec["metadata"]
                blocks = _split_blocks(page_text)
                chunk_idx = 0
                last_prose_context = ""

                for b_type, b_content in blocks:
                    if b_type == "prose":
                        last_prose_context = _extract_unit_context(b_content)
                        pieces = prose_splitter.split_text(b_content)
                        is_table = False
                    elif b_type == "table":
                        pieces = _split_oversized_table(b_content, context_prefix=last_prose_context)
                        is_table = True
                    else:  # chart
                        pieces = _split_chart_block(b_content, context_prefix=last_prose_context)
                        is_table = True

                    for piece in pieces:
                        piece = piece.strip()
                        if not piece:
                            continue
                        chunk_idx += 1
                        chunk_id = f"{meta['doc_type']}_p{meta['page']:03d}_c{chunk_idx:03d}"
                        chunk_meta = dict(meta)
                        chunk_meta.update(
                            {
                                "chunk_id": chunk_id,
                                "chunk_index": chunk_idx,
                                "is_table_chunk": is_table,
                                "char_len": len(piece),
                            }
                        )
                        all_chunks.append({"id": chunk_id, "text": piece, "metadata": chunk_meta})

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as out_f:
        for ch in all_chunks:
            out_f.write(json.dumps(ch, ensure_ascii=False) + "\n")

    return all_chunks


def print_stats(chunks: list[dict]) -> None:
    """Print chunk counts, length stats, duplicate checks, and oversized warnings."""
    console = Console()
    table = Table(title="A2.2: Table-Aware Chunking Summary")
    table.add_column("Document Type", style="cyan")
    table.add_column("Total Chunks", justify="right")
    table.add_column("Prose", justify="right")
    table.add_column("Table/Chart", justify="right", style="magenta")
    table.add_column("Min", justify="right")
    table.add_column("Avg", justify="right")
    table.add_column("Max", justify="right")
    table.add_column(f"> {MAX_TABLE_CHARS} chars", justify="right", style="yellow")

    by_doc: dict[str, list[dict]] = {}
    for ch in chunks:
        by_doc.setdefault(ch["metadata"]["doc_type"], []).append(ch)

    for doc_type, doc_chunks in by_doc.items():
        lens = [c["metadata"]["char_len"] for c in doc_chunks]
        tbl_cnt = sum(1 for c in doc_chunks if c["metadata"]["is_table_chunk"])
        prose_cnt = len(doc_chunks) - tbl_cnt
        oversized = sum(1 for n in lens if n > MAX_TABLE_CHARS)
        table.add_row(
            doc_type,
            str(len(doc_chunks)),
            str(prose_cnt),
            str(tbl_cnt),
            str(min(lens)),
            str(sum(lens) // len(lens)),
            str(max(lens)),
            str(oversized),
        )
    console.print(table)

    all_lens = sorted(c["metadata"]["char_len"] for c in chunks)
    p95 = all_lens[int(0.95 * (len(all_lens) - 1))] if all_lens else 0
    id_dups = len(chunks) - len({c["id"] for c in chunks})
    text_hashes = Counter(hashlib.sha256(c["text"].encode("utf-8")).hexdigest() for c in chunks)
    exact_text_dups = sum(cnt - 1 for cnt in text_hashes.values() if cnt > 1)
    oversized_total = sum(1 for n in all_lens if n > MAX_TABLE_CHARS)

    console.print(
        f"\n[bold]Totals:[/bold] {len(chunks)} chunks | "
        f"p95={p95} chars | max={max(all_lens, default=0)} chars | "
        f"duplicate IDs={id_dups} | exact duplicate texts={exact_text_dups} | "
        f"oversized (>{MAX_TABLE_CHARS} chars)={oversized_total}"
    )
    console.print(f"[bold]Saved:[/bold] {CHUNKS_OUTPUT_PATH}")


def main() -> int:
    chunks = chunk_all()
    print_stats(chunks)
    return 0


if __name__ == "__main__":
    sys.exit(main())
