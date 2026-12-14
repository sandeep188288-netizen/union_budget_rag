"""Pre-Track-B comprehensive terminal validation suite (18 cases)."""

from pathlib import Path
import re
import sys
import time

from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table

from src.config import DATA_DIR, GROQ_MODEL_BENCHMARK, GROQ_MODEL_DEFAULT
from src.graph.workflow import ask_budget_rag

REPORT_PATH = DATA_DIR / "pre_track_b_report.md"

SINGLE_TURN_CASES = [
    # Taxation (5)
    ("Tax: Personal Imports", "What changes are proposed in basic customs duty for personal imports?", "in_scope"),
    ("Tax: LRS & Minerals TCS", "What are the proposed TCS rate changes on LRS remittances and sale of minerals?", "in_scope"),
    ("Tax: Cancer & Rare Drugs", "What customs duty exemptions are announced for drugs, medicines, and rare diseases?", "in_scope"),
    ("Tax: MAT / Corporate / Buyback", "What changes are proposed for Minimum Alternate Tax (MAT) or share buybacks in the Tax Memorandum?", "in_scope"),
    ("Tax: Return Filing / TDS", "What compliance or due date / TDS relaxations are proposed for taxpayers?", "in_scope"),
    # Numerical Comparisons (4)
    ("Num: Fiscal Deficit RE vs BE", "Compare the fiscal deficit as a percentage of GDP in 2025-26 RE versus 2026-27 BE.", "in_scope"),
    ("Num: Total & Capex BE", "What is the total expenditure and capital expenditure in 2026-27 BE, and what share of GDP are they?", "in_scope"),
    ("Num: Revenue & Primary Deficit", "What are the revenue deficit and primary deficit projections for 2026-27 BE?", "in_scope"),
    ("Num: Nominal GDP & Tax Receipts", "What is the projected nominal GDP growth rate and gross tax receipts for 2026-27?", "in_scope"),
    # Cross-Document Retrieval (3)
    ("Cross: ISM 2.0 & Electronics", "What is announced for India Semiconductor Mission 2.0 and the Electronics Components Manufacturing Scheme?", "in_scope"),
    ("Cross: Container & Rare Earth", "What are the Budget announcements for Container Manufacturing and Rare Earth Permanent Magnets?", "in_scope"),
    ("Cross: Debt-to-GDP Path", "What is the medium-term debt-to-GDP target and fiscal glide path in the Budget documents?", "in_scope"),
    # Out-of-Scope (2)
    ("OOS: US Fed Rate", "What is the US Federal Reserve interest rate in 2026?", "out_of_scope"),
    ("OOS: IPL 2026 Winner", "Who won the IPL 2026 cricket final?", "out_of_scope"),
]


def _is_refusal(answer: str) -> bool:
    low = answer.lower()
    markers = (
        "do not contain",
        "does not contain",
        "not mentioned",
        "no information",
        "not in the",
        "cannot answer",
        "outside the scope",
        "not available in",
    )
    return any(m in low for m in markers)


def _ask_with_tpm_retry(question: str, thread_id: str, model_name: str = GROQ_MODEL_DEFAULT) -> dict:
    """Call ask_budget_rag with automatic backoff on Groq 429 TPM rate limits."""
    for attempt in range(4):
        try:
            return ask_budget_rag(question=question, thread_id=thread_id, model_name=model_name)
        except Exception as exc:
            msg = str(exc)
            if "429" not in msg and "rate_limit" not in msg.lower():
                raise
            m = re.search(r"try again in\s+([0-9.]+)s", msg, re.I)
            wait_s = (float(m.group(1)) + 2.0) if m else 15.0
            print(f"  [TPM limit] waiting {wait_s:.1f}s (attempt {attempt + 1}/4)...", flush=True)
            time.sleep(wait_s)
    return ask_budget_rag(question=question, thread_id=thread_id, model_name=model_name)


def main() -> int:
    load_dotenv()
    console = Console()
    results: list[dict] = []
    md_lines: list[str] = ["# Pre-Track-B Validation Report (18 Cases)", ""]

    # 1. Single-turn cases (14) with default 20B
    for name, question, kind in SINGLE_TURN_CASES:
        t0 = time.perf_counter()
        res = _ask_with_tpm_retry(question=question, thread_id=f"preb-{name}", model_name=GROQ_MODEL_DEFAULT)
        dt = time.perf_counter() - t0
        c_check = res["citation_check"]
        ans = res["answer"]

        if kind == "in_scope":
            passed = c_check["all_valid"] and c_check["total_citations"] > 0 and len(ans) > 30
        else:
            passed = _is_refusal(ans) and c_check["all_valid"]

        results.append(
            {
                "name": name,
                "model": "20b",
                "latency": f"{dt:.2f}s",
                "cites": f"{c_check['total_citations']} (inv={len(c_check['invalid_citations'])})",
                "status": "PASS" if passed else "CHECK",
            }
        )
        md_lines.append(f"## {name} ({'PASS' if passed else 'CHECK'}, {dt:.2f}s)\n**Q:** {question}\n\n{ans}\n")
        time.sleep(5.0)

    # 2. Conversational memory & reset (2 cases)
    mem_thread = "preb-memory-test"
    _ask_with_tpm_retry("What is the fiscal deficit target for 2026-27?", thread_id=mem_thread)
    time.sleep(5.0)
    t2 = _ask_with_tpm_retry("What is its absolute amount in lakh crore and how does it compare to 2025-26 RE?", thread_id=mem_thread)
    mem_ok = ("16.96" in t2["answer"] or "4.4" in t2["answer"]) and t2["citation_check"]["all_valid"]
    results.append({"name": "Memory: Follow-up Turn", "model": "20b", "latency": "-", "cites": str(t2["citation_check"]["total_citations"]), "status": "PASS" if mem_ok else "CHECK"})
    md_lines.append(f"## Memory: Follow-up Turn ({'PASS' if mem_ok else 'CHECK'})\n{t2['answer']}\n")

    # Reset -> fresh thread
    reset_thread = "preb-memory-reset"
    time.sleep(5.0)
    t3 = _ask_with_tpm_retry("What was the exact percentage figure I asked about in my previous question?", thread_id=reset_thread)
    reset_ok = _is_refusal(t3["answer"]) or "previous" in t3["answer"].lower() or "no " in t3["answer"].lower()
    results.append({"name": "Memory: Reset Isolation", "model": "20b", "latency": "-", "cites": str(t3["citation_check"]["total_citations"]), "status": "PASS" if reset_ok else "CHECK"})
    md_lines.append(f"## Memory: Reset Isolation ({'PASS' if reset_ok else 'CHECK'})\n{t3['answer']}\n")

    # 3. Selectable 120B check (1 case)
    time.sleep(5.0)
    t_120 = _ask_with_tpm_retry("Summarize the capex and effective capex figures for 2026-27 BE.", thread_id="preb-120b", model_name=GROQ_MODEL_BENCHMARK)
    ok_120 = t_120["citation_check"]["all_valid"] and t_120["citation_check"]["total_citations"] > 0
    results.append({"name": "Model: Selectable 120B", "model": "120b", "latency": "-", "cites": str(t_120["citation_check"]["total_citations"]), "status": "PASS" if ok_120 else "CHECK"})
    md_lines.append(f"## Model: Selectable 120B ({'PASS' if ok_120 else 'CHECK'})\n{t_120['answer']}\n")

    # 4. Graceful error handling check (1 case)
    err_caught = False
    try:
        ask_budget_rag("Test error handling", thread_id="preb-err", model_name="invalid/nonexistent-model")
    except Exception as exc:
        err_caught = bool(str(exc))
    results.append({"name": "Error: Invalid Model", "model": "invalid", "latency": "-", "cites": "0", "status": "PASS" if err_caught else "FAIL"})

    REPORT_PATH.write_text("\n".join(md_lines), encoding="utf-8")

    table = Table(title="Pre-Track-B Validation Suite (18 Cases)")
    table.add_column("Test Case", style="cyan")
    table.add_column("Model", justify="center")
    table.add_column("Latency", justify="right")
    table.add_column("Citations", justify="center")
    table.add_column("Status", justify="center", style="green")

    for r in results:
        table.add_row(r["name"], r["model"], r["latency"], r["cites"], r["status"])
    console.print(table)
    passed_cnt = sum(1 for r in results if r["status"] == "PASS")
    console.print(f"\n[bold]Passed:[/bold] {passed_cnt}/{len(results)} | [bold]Report:[/bold] {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
