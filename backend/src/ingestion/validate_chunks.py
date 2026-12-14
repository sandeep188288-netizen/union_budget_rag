"""Pre-indexing quality pass: 4-PDF table reconciliation, short-chunk cleanup, and BGE 512-token validation."""

from collections import Counter
import gc
import hashlib
import json
from pathlib import Path
import re
import sys

import pdfplumber
from rich.console import Console
from rich.table import Table
from transformers import AutoTokenizer

from src.config import BUDGET_DOCUMENTS, EMBEDDING_MODEL, PROCESSED_DATA_DIR, RAW_PDF_DIR

CHUNKS_PATH = PROCESSED_DATA_DIR / "chunks.jsonl"
MAX_BGE_TOKENS = 512
SEP_ROW_RE = re.compile(r"^\|(?:\s*:?-{3,}:?\s*\|)+$")
FIN_OR_MEANINGFUL_RE = re.compile(r"(?:₹|%|crore|lakh|rs\.?|#|tax|gdp|fiscal|deficit|budget)", re.I)


def reconcile_tables() -> list[dict]:
    """Reconcile pdfplumber find_tables() detections against parsed JSONL across all 4 PDFs."""
    rows: list[dict] = []
    for spec in BUDGET_DOCUMENTS:
        pdf_path = RAW_PDF_DIR / spec.filename
        jsonl_path = PROCESSED_DATA_DIR / f"{spec.doc_type}.jsonl"
        pages_text = [
            json.loads(ln)["text"].lower()
            for ln in jsonl_path.read_text(encoding="utf-8").splitlines()
        ]

        found_boxes = 0
        false_boxes = 0
        captured_in_text = 0
        missing_pages: list[int] = []

        with pdfplumber.open(str(pdf_path)) as pdf:
            for idx, page in enumerate(pdf.pages):
                found_boxes += len(page.find_tables())
                extracted = page.extract_tables() or []
                txt = pages_text[idx] if idx < len(pages_text) else ""
                for tbl in extracted:
                    cleaned = [[str(c or "").strip() for c in r] for r in tbl if any(str(c or "").strip() for c in r)]
                    width = max((len(r) for r in cleaned), default=0)
                    if width < 2 or len(cleaned) < 2:
                        false_boxes += 1
                        continue
                    nums = [c for r in cleaned for c in r if any(ch.isdigit() for ch in c) and len(c) >= 3]
                    if not nums:
                        captured_in_text += 1
                        continue
                    missed = [n for n in nums if n.split()[0].lower() not in txt]
                    if len(missed) / len(nums) <= 0.25:
                        captured_in_text += 1
                    else:
                        missing_pages.append(idx + 1)

        # Any find_tables() boxes not yielding a 2+ col extract_tables() entry are also false/layout boxes.
        false_total = max(false_boxes, found_boxes - captured_in_text - len(missing_pages))
        rows.append(
            {
                "file": spec.filename,
                "found_boxes": found_boxes,
                "false_layout": false_total,
                "captured": captured_in_text,
                "missing_tables": len(missing_pages),
                "missing_pages": missing_pages,
            }
        )
        gc.collect()
    return rows


def _is_meaningless_short_chunk(text: str) -> bool:
    """Return True for standalone page numbers or empty/boilerplate noise under 30 chars."""
    stripped = text.strip().strip("*_#- ")
    if not stripped:
        return True
    if len(stripped) < 30:
        if stripped.isdigit():
            return True
        if not FIN_OR_MEANINGFUL_RE.search(stripped) and len(stripped.split()) <= 3:
            return True
    return False


def _token_len(tokenizer: AutoTokenizer, text: str) -> int:
    return len(tokenizer.encode(text, add_special_tokens=True, truncation=False))


def _split_table_by_tokens(tokenizer: AutoTokenizer, text: str, max_tokens: int = MAX_BGE_TOKENS) -> list[str]:
    """Split an oversized table chunk by complete rows, repeating headers + unit prefix."""
    lines = text.splitlines()
    sep_idx = next((i for i, ln in enumerate(lines[:5]) if SEP_ROW_RE.match(ln.strip())), None)
    if sep_idx is None or sep_idx == 0:
        return _split_lines_by_tokens(tokenizer, text, max_tokens=max_tokens)

    header_block = "\n".join(lines[: sep_idx + 1])
    data_rows = lines[sep_idx + 1 :]
    if not data_rows:
        return [header_block]

    parts: list[str] = []
    cur_rows: list[str] = []
    for row in data_rows:
        candidate = header_block + "\n" + "\n".join([*cur_rows, row])
        if cur_rows and _token_len(tokenizer, candidate) > max_tokens:
            parts.append(header_block + "\n" + "\n".join(cur_rows))
            cur_rows = [row]
        else:
            cur_rows.append(row)
    if cur_rows:
        parts.append(header_block + "\n" + "\n".join(cur_rows))
    return parts


def _split_lines_by_tokens(tokenizer: AutoTokenizer, text: str, max_tokens: int = MAX_BGE_TOKENS) -> list[str]:
    """Split oversized prose/chart chunks cleanly on line or word boundaries <= max_tokens."""
    lines = text.splitlines()
    parts: list[str] = []
    buf: list[str] = []

    for ln in lines:
        candidate = "\n".join([*buf, ln])
        if buf and _token_len(tokenizer, candidate) > max_tokens:
            parts.append("\n".join(buf))
            buf = [ln]
        elif not buf and _token_len(tokenizer, ln) > max_tokens:
            words = ln.split()
            w_buf: list[str] = []
            for w in words:
                w_cand = " ".join([*w_buf, w])
                if w_buf and _token_len(tokenizer, w_cand) > max_tokens:
                    parts.append(" ".join(w_buf))
                    w_buf = [w]
                else:
                    w_buf.append(w)
            if w_buf:
                buf = [" ".join(w_buf)]
        else:
            buf.append(ln)

    if buf:
        parts.append("\n".join(buf))
    return parts


def validate_and_clean_chunks(chunks_path: Path = CHUNKS_PATH) -> dict:
    """Clean meaningless short chunks and enforce <= 512 BGE tokens (with special tokens)."""
    if not chunks_path.exists():
        raise FileNotFoundError(f"Missing {chunks_path}. Run A2.2 chunker first.")

    tokenizer = AutoTokenizer.from_pretrained(EMBEDDING_MODEL)
    raw_chunks = [json.loads(ln) for ln in chunks_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    before_count = len(raw_chunks)

    removed_short: list[str] = []
    split_oversized = 0
    cleaned_chunks: list[dict] = []
    page_counters: dict[tuple[str, int], int] = {}

    for ch in raw_chunks:
        text = ch["text"].strip()
        if _is_meaningless_short_chunk(text):
            removed_short.append(text)
            continue

        tok_cnt = _token_len(tokenizer, text)
        meta = dict(ch["metadata"])
        is_tbl = bool(meta.get("is_table_chunk"))

        if tok_cnt <= MAX_BGE_TOKENS:
            pieces = [text]
        else:
            split_oversized += 1
            if is_tbl:
                pieces = _split_table_by_tokens(tokenizer, text, MAX_BGE_TOKENS)
            else:
                pieces = _split_lines_by_tokens(tokenizer, text, MAX_BGE_TOKENS)

        for piece in pieces:
            piece = piece.strip()
            if not piece:
                continue
            key = (meta["doc_type"], int(meta["page"]))
            page_counters[key] = page_counters.get(key, 0) + 1
            idx = page_counters[key]
            cid = f"{meta['doc_type']}_p{meta['page']:03d}_c{idx:03d}"
            p_tok = _token_len(tokenizer, piece)

            new_meta = dict(meta)
            new_meta.update(
                {
                    "chunk_id": cid,
                    "chunk_index": idx,
                    "char_len": len(piece),
                    "token_len": p_tok,
                }
            )
            cleaned_chunks.append({"id": cid, "text": piece, "metadata": new_meta})

    with chunks_path.open("w", encoding="utf-8") as f:
        for ch in cleaned_chunks:
            f.write(json.dumps(ch, ensure_ascii=False) + "\n")

    tok_lens = sorted(c["metadata"]["token_len"] for c in cleaned_chunks)
    p95 = tok_lens[int(0.95 * (len(tok_lens) - 1))] if tok_lens else 0
    over_512 = sum(1 for t in tok_lens if t > MAX_BGE_TOKENS)
    id_dups = len(cleaned_chunks) - len({c["id"] for c in cleaned_chunks})
    text_hashes = Counter(hashlib.sha256(c["text"].encode("utf-8")).hexdigest() for c in cleaned_chunks)
    exact_dups = sum(cnt - 1 for cnt in text_hashes.values() if cnt > 1)

    return {
        "before_count": before_count,
        "after_count": len(cleaned_chunks),
        "removed_short_count": len(removed_short),
        "removed_samples": removed_short[:10],
        "split_oversized_count": split_oversized,
        "tok_min": min(tok_lens, default=0),
        "tok_avg": (sum(tok_lens) // len(tok_lens)) if tok_lens else 0,
        "tok_p95": p95,
        "tok_max": max(tok_lens, default=0),
        "over_512": over_512,
        "id_dups": id_dups,
        "exact_dups": exact_dups,
    }


def main() -> int:
    console = Console()
    rec_rows = reconcile_tables()

    t1 = Table(title="Pre-Indexing: 4-PDF Table Reconciliation (156 Detected vs Extracted)")
    t1.add_column("PDF", style="cyan")
    t1.add_column("find_tables()", justify="right")
    t1.add_column("False/Layout Boxes", justify="right", style="yellow")
    t1.add_column("Captured in JSONL", justify="right", style="green")
    t1.add_column("Missing Tables", justify="right", style="red")
    t1.add_column("Missing Pages", style="white")

    for r in rec_rows:
        t1.add_row(
            r["file"],
            str(r["found_boxes"]),
            str(r["false_layout"]),
            str(r["captured"]),
            str(r["missing_tables"]),
            str(r["missing_pages"] or "None"),
        )
    console.print(t1)

    stats = validate_and_clean_chunks()
    console.print("\n[bold]Chunk & BGE-Tokenizer Validation (<= 512 tokens incl. special tokens):[/bold]")
    console.print(
        f"Before: {stats['before_count']} | Removed meaningless short: {stats['removed_short_count']} | "
        f"Split oversized (>512 tok): {stats['split_oversized_count']} | After: {stats['after_count']}"
    )
    console.print(f"Removed samples: {stats['removed_samples']}")
    console.print(
        f"Tokens -> min={stats['tok_min']} | avg={stats['tok_avg']} | "
        f"p95={stats['tok_p95']} | max={stats['tok_max']} | >512={stats['over_512']}"
    )
    console.print(f"Duplicate IDs={stats['id_dups']} | Exact duplicate texts={stats['exact_dups']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
