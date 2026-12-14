"""Sequential hybrid PDF parser (PyMuPDF4LLM + PDFPlumber) without duplicate tables."""

import gc
import json
from pathlib import Path
import re
import sys

import pdfplumber
import pymupdf
import pymupdf4llm
from rich.console import Console
from rich.table import Table

from src.config import BUDGET_DOCUMENTS, PROCESSED_DATA_DIR, RAW_PDF_DIR, DocumentSpec

HEADING_RE = re.compile(r"^(#{1,3})\s+(.+)$", re.MULTILINE)
PRINTED_PAGE_RE = re.compile(r"^\d{1,3}$")
SEP_ROW_RE = re.compile(r"^\|(?:\s*:?-{3,}:?\s*\|)+$")


def _clean_cell(cell: str | None) -> str:
    if not cell:
        return ""
    return re.sub(r"\s+", " ", str(cell).replace("|", "\\|")).strip()


def _table_to_markdown(rows: list[list[str | None]]) -> str:
    """Convert a PDFPlumber 2D table into a clean Markdown pipe table."""
    cleaned = [[_clean_cell(c) for c in row] for row in rows if any(_clean_cell(c) for c in row)]
    if not cleaned:
        return ""
    width = max(len(r) for r in cleaned)
    if width < 2:
        return ""
    normalized = [r + [""] * (width - len(r)) for r in cleaned]
    header = "| " + " | ".join(normalized[0]) + " |"
    sep = "| " + " | ".join(["---"] * width) + " |"
    body = ["| " + " | ".join(r) + " |" for r in normalized[1:]]
    return "\n".join([header, sep, *body])


def _split_md_table_blocks(text: str) -> list[tuple[int, int, list[str]]]:
    """Return (start_line, end_line_exclusive, lines) for Markdown pipe tables."""
    lines = text.splitlines()
    blocks: list[tuple[int, int, list[str]]] = []
    i = 0
    while i < len(lines):
        if lines[i].lstrip().startswith("|"):
            start = i
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                i += 1
            block = lines[start:i]
            if len(block) >= 2 and any(SEP_ROW_RE.match(b.strip()) for b in block[:3]):
                blocks.append((start, i, block))
        else:
            i += 1
    return blocks


def _is_clean_md_table(block_lines: list[str]) -> bool:
    """Heuristic check for whether a PyMuPDF4LLM pipe table is well-formed."""
    col_counts = [line.count("|") - 1 for line in block_lines if line.strip()]
    if not col_counts or min(col_counts) < 2:
        return False
    if len(set(col_counts)) > 1:
        return False
    # Check for fragmented header cells (many <br> or empty cells in header row)
    header = block_lines[0]
    if header.count("<br>") >= max(3, col_counts[0]):
        return False
    return True


def _table_signature_tokens(text: str) -> set[str]:
    """Extract alphanumeric tokens from a table for duplicate detection."""
    return {tok.lower() for tok in re.findall(r"[a-zA-Z0-9.]+", text) if len(tok) >= 3}


def _reconcile_page_tables(
    md_text: str,
    plumber_tables_raw: list[list[list[str | None]]],
) -> tuple[str, dict[str, int]]:
    """Retain clean PyMuPDF4LLM tables, replace broken ones, append missing ones."""
    stats = {"retained": 0, "replaced": 0, "appended": 0}
    plumber_mds = [_table_to_markdown(t) for t in plumber_tables_raw]
    plumber_mds = [m for m in plumber_mds if m]

    if not plumber_mds:
        md_blocks = _split_md_table_blocks(md_text)
        stats["retained"] = len(md_blocks)
        return md_text, stats

    lines = md_text.splitlines()
    md_blocks = _split_md_table_blocks(md_text)
    used_plumber: set[int] = set()
    replacements: list[tuple[int, int, str]] = []

    for idx, (start, end, block) in enumerate(md_blocks):
        if _is_clean_md_table(block):
            stats["retained"] += 1
            if idx < len(plumber_mds):
                used_plumber.add(idx)
        elif idx < len(plumber_mds):
            replacements.append((start, end, plumber_mds[idx]))
            used_plumber.add(idx)
            stats["replaced"] += 1
        else:
            stats["retained"] += 1

    # Apply replacements from bottom to top to preserve line indices.
    for start, end, new_md in reversed(replacements):
        lines[start:end] = new_md.splitlines()

    reconciled = "\n".join(lines)
    existing_tokens = _table_signature_tokens(reconciled)

    # Append only genuinely missing tables from PDFPlumber.
    missing_mds: list[str] = []
    for idx, p_md in enumerate(plumber_mds):
        if idx in used_plumber:
            continue
        p_tokens = _table_signature_tokens(p_md)
        if not p_tokens:
            continue
        overlap = len(p_tokens & existing_tokens) / max(len(p_tokens), 1)
        if overlap < 0.65:
            missing_mds.append(p_md)
            stats["appended"] += 1
            existing_tokens |= p_tokens

    if missing_mds:
        reconciled = reconciled.rstrip() + "\n\n" + "\n\n".join(missing_mds)

    return reconciled, stats


def _detect_printed_page(text: str) -> str | None:
    """Identify printed page number from the top or bottom lines of a page."""
    non_empty = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not non_empty:
        return None
    for candidate in (non_empty[0], non_empty[-1]):
        clean = candidate.strip("*_# ")
        if PRINTED_PAGE_RE.match(clean):
            return clean
    return None


def _extract_latest_heading(text: str, current_section: str) -> str:
    matches = HEADING_RE.findall(text)
    if not matches:
        return current_section
    last_heading = matches[-1][1].strip("*_ ")
    return last_heading or current_section


def parse_document(doc_spec: DocumentSpec, output_dir: Path = PROCESSED_DATA_DIR) -> dict[str, int | str]:
    """Parse one PDF sequentially and save per-page JSONL records."""
    pdf_path = RAW_PDF_DIR / doc_spec.filename
    if not pdf_path.exists():
        raise FileNotFoundError(f"Missing PDF: {pdf_path}")

    output_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = output_dir / f"{doc_spec.doc_type}.jsonl"

    # Primary pass with PyMuPDF4LLM
    try:
        with pymupdf.open(str(pdf_path)) as fitz_doc:
            md_pages = pymupdf4llm.to_markdown(fitz_doc, page_chunks=True)
    except Exception as exc:
        # Fallback to plain PyMuPDF text if PyMuPDF4LLM fails on a document
        md_pages = []
        with pymupdf.open(str(pdf_path)) as fitz_doc:
            for p in fitz_doc:
                md_pages.append({"text": p.get_text("text") or ""})
        print(f"[WARN] PyMuPDF4LLM fallback for {doc_spec.filename}: {exc}", file=sys.stderr)

    total_pages = len(md_pages)
    totals = {"retained": 0, "replaced": 0, "appended": 0, "errors": 0}
    current_section = doc_spec.title

    with pdfplumber.open(str(pdf_path)) as plumber_pdf, jsonl_path.open("w", encoding="utf-8") as out_f:
        for idx, page_chunk in enumerate(md_pages):
            raw_md = (page_chunk.get("text") or "").strip()
            plumber_tables: list[list[list[str | None]]] = []
            try:
                if idx < len(plumber_pdf.pages):
                    plumber_tables = plumber_pdf.pages[idx].extract_tables() or []
                reconciled_text, stats = _reconcile_page_tables(raw_md, plumber_tables)
            except Exception as exc:
                reconciled_text = raw_md
                stats = {"retained": 0, "replaced": 0, "appended": 0}
                totals["errors"] += 1
                print(f"[WARN] {doc_spec.filename} page {idx + 1}: {exc}", file=sys.stderr)

            reconciled_text = re.sub(r"\n{3,}", "\n\n", reconciled_text).strip()
            current_section = _extract_latest_heading(reconciled_text, current_section)
            printed_page = _detect_printed_page(reconciled_text)
            has_table = (stats["retained"] + stats["replaced"] + stats["appended"]) > 0

            totals["retained"] += stats["retained"]
            totals["replaced"] += stats["replaced"]
            totals["appended"] += stats["appended"]

            record = {
                "text": reconciled_text,
                "metadata": {
                    "doc_type": doc_spec.doc_type,
                    "title": doc_spec.title,
                    "source_file": doc_spec.filename,
                    "source_url": doc_spec.source_url,
                    "financial_year": doc_spec.financial_year,
                    "page": idx + 1,
                    "printed_page": printed_page,
                    "section": current_section,
                    "has_table": has_table,
                },
            }
            out_f.write(json.dumps(record, ensure_ascii=False) + "\n")

    gc.collect()
    return {
        "file": doc_spec.filename,
        "output": str(jsonl_path.relative_to(output_dir.parent.parent)),
        "pages": total_pages,
        "retained": totals["retained"],
        "replaced": totals["replaced"],
        "appended": totals["appended"],
        "errors": totals["errors"],
    }


def parse_all() -> list[dict[str, int | str]]:
    """Parse all configured 2026-27 Budget PDFs sequentially."""
    return [parse_document(spec) for spec in BUDGET_DOCUMENTS]


def print_summary(results: list[dict[str, int | str]]) -> None:
    console = Console()
    table = Table(title="A2.1: Hybrid PDF Parsing & Table Deduplication Summary")
    table.add_column("PDF", style="cyan")
    table.add_column("Pages", justify="right")
    table.add_column("Retained", justify="right", style="green")
    table.add_column("Replaced", justify="right", style="yellow")
    table.add_column("Appended", justify="right", style="magenta")
    table.add_column("Errors", justify="right", style="red")
    table.add_column("Output JSONL", style="white")

    for r in results:
        table.add_row(
            str(r["file"]),
            str(r["pages"]),
            str(r["retained"]),
            str(r["replaced"]),
            str(r["appended"]),
            str(r["errors"]),
            str(r["output"]),
        )
    console.print(table)


def main() -> int:
    results = parse_all()
    print_summary(results)
    return 0


if __name__ == "__main__":
    sys.exit(main())
