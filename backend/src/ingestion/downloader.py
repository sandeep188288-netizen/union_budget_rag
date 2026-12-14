"""Modular downloader and validator for official Indian Union Budget 2026-27 PDFs."""

from dataclasses import dataclass
from pathlib import Path
import re
import sys

import httpx
from pypdf import PdfReader
from rich.console import Console
from rich.table import Table

RAW_PDF_DIR = Path("data/raw_pdfs")
REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}
FY_PATTERN = re.compile(r"2026\s*[-–]\s*(?:20)?27")


@dataclass(frozen=True)
class BudgetDocument:
    """Metadata for an official Union Budget PDF."""

    doc_type: str
    title: str
    filename: str
    url: str


BUDGET_DOCUMENTS: list[BudgetDocument] = [
    BudgetDocument(
        doc_type="speech",
        title="Budget Speech (2026-27)",
        filename="budget_speech.pdf",
        url="https://www.indiabudget.gov.in/doc/budget_speech.pdf",
    ),
    BudgetDocument(
        doc_type="tax_memo",
        title="Memorandum Explaining Finance Bill",
        filename="memo.pdf",
        url="https://www.indiabudget.gov.in/doc/memo.pdf",
    ),
    BudgetDocument(
        doc_type="budget_glance",
        title="Budget at a Glance (Complete)",
        filename="budget_at_a_glance.pdf",
        url="https://www.indiabudget.gov.in/doc/Budget_at_Glance/budget_at_a_glance.pdf",
    ),
    BudgetDocument(
        doc_type="frbm",
        title="FRBM / Fiscal Policy Statements",
        filename="frbm1.pdf",
        url="https://www.indiabudget.gov.in/doc/frbm1.pdf",
    ),
]


def validate_pdf(file_path: Path) -> tuple[bool, int, bool, str]:
    """Validate PDF magic bytes, readability, page count, and FY 2026-27 mention."""
    if not file_path.exists() or file_path.stat().st_size == 0:
        return False, 0, False, "File missing or empty"

    with file_path.open("rb") as f:
        header = f.read(8)
    if not header.startswith(b"%PDF-"):
        return False, 0, False, f"Invalid PDF header: {header!r}"

    try:
        reader = PdfReader(str(file_path))
        page_count = len(reader.pages)
        if page_count == 0:
            return False, 0, False, "PDF has 0 pages"

        sample_text = "\n".join(
            (reader.pages[i].extract_text() or "") for i in range(min(5, page_count))
        )
        fy_ok = bool(FY_PATTERN.search(sample_text))
        return True, page_count, fy_ok, "OK"
    except Exception as exc:
        return False, 0, False, f"Corrupt PDF: {exc}"


def download_document(
    doc: BudgetDocument,
    output_dir: Path = RAW_PDF_DIR,
    client: httpx.Client | None = None,
) -> dict[str, str]:
    """Download one Budget PDF if not already present and valid."""
    output_dir.mkdir(parents=True, exist_ok=True)
    target_path = output_dir / doc.filename

    # Avoid duplicate downloads if local file already passes integrity checks.
    if target_path.exists():
        valid, pages, fy_ok, msg = validate_pdf(target_path)
        if valid:
            size_mb = target_path.stat().st_size / (1024 * 1024)
            return {
                "title": doc.title,
                "filename": doc.filename,
                "status": "SKIPPED (exists)",
                "http": "-",
                "size": f"{size_mb:.2f} MB",
                "pages": str(pages),
                "fy": "PASS" if fy_ok else "WARN",
                "integrity": msg,
            }

    owns_client = client is None
    if owns_client:
        client = httpx.Client(follow_redirects=True, timeout=60.0, headers=REQUEST_HEADERS)

    try:
        temp_path = target_path.with_suffix(".pdf.part")
        with client.stream("GET", doc.url) as response:
            http_status = str(response.status_code)
            if response.status_code != 200:
                return {
                    "title": doc.title,
                    "filename": doc.filename,
                    "status": "FAILED",
                    "http": http_status,
                    "size": "-",
                    "pages": "-",
                    "fy": "-",
                    "integrity": f"HTTP {response.status_code}",
                }

            expected_len = response.headers.get("content-length")
            with temp_path.open("wb") as f:
                for chunk in response.iter_bytes(chunk_size=65536):
                    f.write(chunk)

        actual_size = temp_path.stat().st_size
        if expected_len and int(expected_len) != actual_size:
            temp_path.unlink(missing_ok=True)
            return {
                "title": doc.title,
                "filename": doc.filename,
                "status": "FAILED",
                "http": http_status,
                "size": f"{actual_size} B",
                "pages": "-",
                "fy": "-",
                "integrity": f"Size mismatch (expected {expected_len} B)",
            }

        temp_path.replace(target_path)
        valid, pages, fy_ok, msg = validate_pdf(target_path)
        size_mb = actual_size / (1024 * 1024)
        return {
            "title": doc.title,
            "filename": doc.filename,
            "status": "DOWNLOADED" if valid else "FAILED",
            "http": http_status,
            "size": f"{size_mb:.2f} MB",
            "pages": str(pages),
            "fy": "PASS" if fy_ok else "WARN",
            "integrity": msg,
        }
    except Exception as exc:
        return {
            "title": doc.title,
            "filename": doc.filename,
            "status": "FAILED",
            "http": "ERR",
            "size": "-",
            "pages": "-",
            "fy": "-",
            "integrity": str(exc),
        }
    finally:
        if owns_client and client is not None:
            client.close()


def download_all(output_dir: Path = RAW_PDF_DIR) -> list[dict[str, str]]:
    """Download and validate all configured 2026-27 Budget PDFs."""
    results: list[dict[str, str]] = []
    with httpx.Client(follow_redirects=True, timeout=60.0, headers=REQUEST_HEADERS) as client:
        for doc in BUDGET_DOCUMENTS:
            results.append(download_document(doc, output_dir=output_dir, client=client))
    return results


def print_summary(results: list[dict[str, str]]) -> None:
    """Render a terminal summary table of download and validation results."""
    console = Console()
    table = Table(title="Union Budget 2026-27 PDF Download & Validation")
    table.add_column("Document", style="cyan")
    table.add_column("File", style="white")
    table.add_column("Status", style="green")
    table.add_column("HTTP", justify="right")
    table.add_column("Size", justify="right")
    table.add_column("Pages", justify="right")
    table.add_column("FY 2026-27", justify="center")
    table.add_column("Integrity", style="magenta")

    for row in results:
        table.add_row(
            row["title"],
            row["filename"],
            row["status"],
            row["http"],
            row["size"],
            row["pages"],
            row["fy"],
            row["integrity"],
        )
    console.print(table)


def main() -> int:
    results = download_all()
    print_summary(results)
    failed = [r for r in results if r["status"] == "FAILED"]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
