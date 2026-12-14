"""Sequential multi-parser audit for downloaded Union Budget 2026-27 PDFs."""

from dataclasses import dataclass
import gc
from pathlib import Path
import re
import sys
import time

import fitz  # PyMuPDF
import pdfplumber
import pymupdf4llm
from pypdf import PdfReader
from rich.console import Console
from rich.table import Table

RAW_PDF_DIR = Path("data/raw_pdfs")
REPORT_PATH = Path("data/audit_report.md")

PDF_FILES = [
    ("budget_speech.pdf", "Budget Speech (2026-27)"),
    ("memo.pdf", "Memorandum Explaining Finance Bill"),
    ("budget_at_a_glance.pdf", "Budget at a Glance (Complete)"),
    ("frbm1.pdf", "FRBM / Fiscal Policy Statements"),
]

FIN_TOKEN_RE = re.compile(r"(?:₹|Rs\.?|crore|lakh|%|\b\d{1,3}(?:,\d{2,3})+(?:\.\d+)?\b)", re.I)


@dataclass
class PdfAuditSummary:
    """Aggregated audit metrics for one PDF."""

    filename: str
    title: str
    size_mb: float
    pages: int
    avg_chars: int
    min_chars: int
    max_chars: int
    low_text_pages: int
    scanned_pages: int
    multicolumn_pages: int
    table_pages: int
    total_tables: int
    max_table_cols: int
    sample_page: int
    pymupdf4llm_sec: float
    pdfplumber_sec: float
    pypdf_sec: float
    fin_tokens_mupdf: int
    fin_tokens_plumber: int
    fin_tokens_pypdf: int
    has_md_pipes: bool
    recommendation: str
    snippets: dict[str, str]


def _is_multicolumn(page: fitz.Page) -> bool:
    """Detect whether text blocks on a page are split across left/right columns."""
    blocks = page.get_text("blocks")
    if len(blocks) < 4:
        return False
    mid_x = page.rect.width / 2.0
    left = sum(1 for b in blocks if b[6] == 0 and b[2] < mid_x * 1.05 and (b[2] - b[0]) < mid_x * 0.9)
    right = sum(1 for b in blocks if b[6] == 0 and b[0] > mid_x * 0.95 and (b[2] - b[0]) < mid_x * 0.9)
    return left >= 2 and right >= 2


def _extract_pymupdf4llm_page(pdf_path: Path, page_idx: int) -> tuple[str, float]:
    t0 = time.perf_counter()
    chunks = pymupdf4llm.to_markdown(str(pdf_path), pages=[page_idx], page_chunks=True)
    elapsed = time.perf_counter() - t0
    text = chunks[0]["text"] if chunks else ""
    return text, elapsed


def _extract_pdfplumber_page(pdf_path: Path, page_idx: int) -> tuple[str, float]:
    t0 = time.perf_counter()
    with pdfplumber.open(str(pdf_path)) as pdf:
        page = pdf.pages[page_idx]
        text = page.extract_text() or ""
        tables = page.extract_tables() or []
        if tables:
            table_lines = [" | ".join((cell or "").replace("\n", " ").strip() for cell in row) for row in tables[0][:8]]
            text = text + "\n[Table 1 Preview]\n" + "\n".join(table_lines)
    elapsed = time.perf_counter() - t0
    return text, elapsed


def _extract_pypdf_page(pdf_path: Path, page_idx: int) -> tuple[str, float]:
    t0 = time.perf_counter()
    reader = PdfReader(str(pdf_path))
    text = reader.pages[page_idx].extract_text() or ""
    elapsed = time.perf_counter() - t0
    return text, elapsed


def _preview(text: str, max_lines: int = 10) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n".join(lines[:max_lines]) if lines else "(empty)"


def audit_single_pdf(pdf_path: Path, title: str) -> PdfAuditSummary:
    """Audit one PDF sequentially with minimal memory footprint."""
    size_mb = pdf_path.stat().st_size / (1024 * 1024)

    char_counts: list[int] = []
    low_text_pages = 0
    scanned_pages = 0
    multicolumn_pages = 0

    with fitz.open(str(pdf_path)) as doc:
        pages = len(doc)
        for page in doc:
            txt = page.get_text("text") or ""
            n_chars = len(txt.strip())
            char_counts.append(n_chars)
            if n_chars < 50:
                low_text_pages += 1
                if len(page.get_images(full=False)) > 0:
                    scanned_pages += 1
            if _is_multicolumn(page):
                multicolumn_pages += 1

    table_pages = 0
    total_tables = 0
    max_table_cols = 0
    best_table_page = 0
    best_table_score = -1

    with pdfplumber.open(str(pdf_path)) as pdf:
        for idx, page in enumerate(pdf.pages):
            tables = page.find_tables()
            if tables:
                table_pages += 1
                total_tables += len(tables)
                for tbl in tables:
                    cols = len(tbl.rows[0].cells) if tbl.rows else 0
                    max_table_cols = max(max_table_cols, cols)
                score = len(tables) * 10 + max_table_cols
                if score > best_table_score:
                    best_table_score = score
                    best_table_page = idx

    # Pick representative page: most table-rich page, or page 2 (0-indexed 1) for prose
    sample_idx = best_table_page if total_tables > 0 else min(1, pages - 1)

    mupdf_text, t_mupdf = _extract_pymupdf4llm_page(pdf_path, sample_idx)
    plumber_text, t_plumber = _extract_pdfplumber_page(pdf_path, sample_idx)
    pypdf_text, t_pypdf = _extract_pypdf_page(pdf_path, sample_idx)

    fin_mupdf = len(FIN_TOKEN_RE.findall(mupdf_text))
    fin_plumber = len(FIN_TOKEN_RE.findall(plumber_text))
    fin_pypdf = len(FIN_TOKEN_RE.findall(pypdf_text))
    has_md_pipes = "|" in mupdf_text and "---" in mupdf_text

    if total_tables == 0:
        rec = "PyMuPDF4LLM (prose-only, clean Markdown)"
    elif has_md_pipes and fin_mupdf >= fin_plumber * 0.85:
        rec = "PyMuPDF4LLM primary + PDFPlumber fallback for dense tables"
    else:
        rec = "Hybrid: PyMuPDF4LLM for text + PDFPlumber for table pages"

    gc.collect()
    return PdfAuditSummary(
        filename=pdf_path.name,
        title=title,
        size_mb=size_mb,
        pages=pages,
        avg_chars=sum(char_counts) // max(pages, 1),
        min_chars=min(char_counts) if char_counts else 0,
        max_chars=max(char_counts) if char_counts else 0,
        low_text_pages=low_text_pages,
        scanned_pages=scanned_pages,
        multicolumn_pages=multicolumn_pages,
        table_pages=table_pages,
        total_tables=total_tables,
        max_table_cols=max_table_cols,
        sample_page=sample_idx + 1,
        pymupdf4llm_sec=t_mupdf,
        pdfplumber_sec=t_plumber,
        pypdf_sec=t_pypdf,
        fin_tokens_mupdf=fin_mupdf,
        fin_tokens_plumber=fin_plumber,
        fin_tokens_pypdf=fin_pypdf,
        has_md_pipes=has_md_pipes,
        recommendation=rec,
        snippets={
            "PyMuPDF4LLM": _preview(mupdf_text),
            "PDFPlumber": _preview(plumber_text),
            "PyPDF": _preview(pypdf_text),
        },
    )


def save_markdown_report(summaries: list[PdfAuditSummary], report_path: Path = REPORT_PATH) -> None:
    """Write a concise Markdown audit report with parser comparisons."""
    total_pages = sum(s.pages for s in summaries)
    total_size = sum(s.size_mb for s in summaries)
    total_tables = sum(s.total_tables for s in summaries)
    total_scanned = sum(s.scanned_pages for s in summaries)

    lines = [
        "# Union Budget 2026–27 Dataset Audit Report",
        "",
        f"- **Total Documents:** {len(summaries)}",
        f"- **Total Pages:** {total_pages}",
        f"- **Total Size:** {total_size:.2f} MB",
        f"- **Total Detected Tables:** {total_tables}",
        f"- **Scanned / OCR-Required Pages:** {total_scanned}",
        "",
        "## 1. Document Metrics",
        "",
        "| Document | Pages | Size (MB) | Avg Chars/Pg | Low-Text | Scanned | Multi-Col | Table Pgs | Tables | Max Cols |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for s in summaries:
        lines.append(
            f"| {s.filename} | {s.pages} | {s.size_mb:.2f} | {s.avg_chars} | "
            f"{s.low_text_pages} | {s.scanned_pages} | {s.multicolumn_pages} | "
            f"{s.table_pages} | {s.total_tables} | {s.max_table_cols} |"
        )

    lines.extend([
        "",
        "## 2. Representative Page Parser Benchmark",
        "",
        "| Document | Sample Pg | PyMuPDF4LLM (s / fin) | PDFPlumber (s / fin) | PyPDF (s / fin) | MD Pipes | Recommendation |",
        "| :--- | ---: | :---: | :---: | :---: | :---: | :--- |",
    ])
    for s in summaries:
        lines.append(
            f"| {s.filename} | {s.sample_page} | "
            f"{s.pymupdf4llm_sec:.3f}s / {s.fin_tokens_mupdf} | "
            f"{s.pdfplumber_sec:.3f}s / {s.fin_tokens_plumber} | "
            f"{s.pypdf_sec:.3f}s / {s.fin_tokens_pypdf} | "
            f"{'Yes' if s.has_md_pipes else 'No'} | {s.recommendation} |"
        )

    lines.extend(["", "## 3. Sample Extractions (First 10 Non-Empty Lines)"])
    for s in summaries:
        lines.append(f"\n### {s.filename} (Page {s.sample_page})")
        for parser_name, snippet in s.snippets.items():
            lines.append(f"\n**{parser_name}**\n```text\n{snippet}\n```")

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def print_terminal_summary(summaries: list[PdfAuditSummary]) -> None:
    """Display audit results cleanly in the terminal."""
    console = Console()
    table = Table(title="Phase 1D: Union Budget 2026-27 PDF Audit")
    table.add_column("File", style="cyan")
    table.add_column("Pages", justify="right")
    table.add_column("Avg Chars", justify="right")
    table.add_column("Scanned", justify="right")
    table.add_column("Multi-Col", justify="right")
    table.add_column("Tables", justify="right")
    table.add_column("Sample Pg", justify="right")
    table.add_column("Fin Tokens (Mu/Pl/Py)", justify="center")
    table.add_column("Recommendation", style="green")

    for s in summaries:
        table.add_row(
            s.filename,
            str(s.pages),
            str(s.avg_chars),
            str(s.scanned_pages),
            str(s.multicolumn_pages),
            str(s.total_tables),
            str(s.sample_page),
            f"{s.fin_tokens_mupdf}/{s.fin_tokens_plumber}/{s.fin_tokens_pypdf}",
            s.recommendation,
        )
    console.print(table)
    console.print(
        f"\n[bold]Totals:[/bold] {sum(s.pages for s in summaries)} pages, "
        f"{sum(s.size_mb for s in summaries):.2f} MB, "
        f"{sum(s.total_tables for s in summaries)} tables, "
        f"{sum(s.scanned_pages for s in summaries)} scanned pages."
    )
    console.print(f"[bold]Saved full report:[/bold] {REPORT_PATH}")


def main() -> int:
    summaries: list[PdfAuditSummary] = []
    for filename, title in PDF_FILES:
        pdf_path = RAW_PDF_DIR / filename
        if not pdf_path.exists():
            print(f"Missing PDF: {pdf_path}. Run Phase 1C downloader first.", file=sys.stderr)
            return 1
        summaries.append(audit_single_pdf(pdf_path, title))

    save_markdown_report(summaries)
    print_terminal_summary(summaries)
    return 0


if __name__ == "__main__":
    sys.exit(main())
