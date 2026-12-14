"""A4 benchmark: evaluate retrieval quality and compare Groq 20B vs 120B."""

from dataclasses import dataclass
from pathlib import Path
import re
import sys
import time

from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table

from src.config import DATA_DIR, GROQ_MODEL_BENCHMARK, GROQ_MODEL_DEFAULT
from src.graph.workflow import ask_budget_rag

REPORT_PATH = DATA_DIR / "benchmark_a4_report.md"
CITE_RE = re.compile(r"\[[a-z_]+,\s*p\.\s*\d+\]", re.I)


@dataclass(frozen=True)
class BenchmarkCase:
    """Single evaluation question with expected source document(s)."""

    name: str
    question: str
    expected_docs: tuple[str, ...]


BENCHMARK_CASES: tuple[BenchmarkCase, ...] = (
    BenchmarkCase(
        name="Fiscal Deficit & GDP",
        question="What is the fiscal deficit target and nominal GDP growth projection for 2026-27?",
        expected_docs=("frbm", "budget_glance"),
    ),
    BenchmarkCase(
        name="Expenditure & Capex",
        question="What is the total expenditure and capital expenditure in 2026-27 BE?",
        expected_docs=("budget_glance", "speech", "frbm"),
    ),
    BenchmarkCase(
        name="Personal Imports Customs",
        question="What changes are proposed in basic customs duty for personal imports?",
        expected_docs=("speech", "tax_memo"),
    ),
    BenchmarkCase(
        name="LRS & Minerals TCS",
        question="What are the proposed TCS rate changes on Liberalised Remittance Scheme (LRS) and sale of minerals?",
        expected_docs=("speech", "tax_memo"),
    ),
    BenchmarkCase(
        name="Speech Policy Focus",
        question="What key initiatives were announced for semiconductors or manufacturing in the Budget Speech?",
        expected_docs=("speech",),
    ),
)


def run_benchmark() -> tuple[list[dict], list[str]]:
    """Run all benchmark cases against 20B and 120B models."""
    models = (GROQ_MODEL_DEFAULT, GROQ_MODEL_BENCHMARK)
    rows: list[dict] = []
    md_sections: list[str] = [
        "# A4 Benchmark Report: `openai/gpt-oss-20b` vs `openai/gpt-oss-120b`",
        "",
    ]

    for case in BENCHMARK_CASES:
        md_sections.append(f"## {case.name}\n**Question:** {case.question}\n")
        for model_id in models:
            t0 = time.perf_counter()
            err = ""
            answer = ""
            sources = []
            try:
                res = ask_budget_rag(
                    question=case.question,
                    thread_id=f"bench-{case.name}-{model_id}",
                    model_name=model_id,
                )
                answer = res["answer"]
                sources = res["sources"]
            except Exception as exc:
                err = str(exc)
            elapsed = time.perf_counter() - t0

            retrieved_docs = [s["doc_type"] for s in sources]
            doc_hit = any(d in case.expected_docs for d in retrieved_docs)
            has_cites = bool(CITE_RE.search(answer))

            rows.append(
                {
                    "case": case.name,
                    "model": model_id,
                    "latency": elapsed,
                    "doc_hit": doc_hit,
                    "has_cites": has_cites,
                    "top_source": f"{sources[0]['doc_type']} p.{sources[0]['page']}" if sources else "-",
                    "status": "OK" if not err else f"ERR: {err[:40]}",
                }
            )
            md_sections.append(
                f"### {model_id} ({elapsed:.2f}s | hit={doc_hit} | cites={has_cites})\n"
                f"{answer if not err else f'ERROR: {err}'}\n"
            )
            time.sleep(1.0)

    REPORT_PATH.write_text("\n".join(md_sections), encoding="utf-8")
    return rows, md_sections


def main() -> int:
    load_dotenv()
    console = Console()
    rows, _ = run_benchmark()

    table = Table(title="A4: Groq 20B vs 120B Benchmark Results")
    table.add_column("Case", style="cyan")
    table.add_column("Model", style="white")
    table.add_column("Latency", justify="right")
    table.add_column("Doc Hit", justify="center", style="green")
    table.add_column("Citations", justify="center", style="magenta")
    table.add_column("Top Source", style="yellow")
    table.add_column("Status")

    for r in rows:
        table.add_row(
            r["case"],
            r["model"],
            f"{r['latency']:.2f}s",
            "PASS" if r["doc_hit"] else "MISS",
            "YES" if r["has_cites"] else "NO",
            r["top_source"],
            r["status"],
        )
    console.print(table)
    console.print(f"\n[bold]Saved full side-by-side answers:[/bold] {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
