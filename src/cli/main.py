"""Terminal CLI for the Indian Union Budget 2026-27 RAG assistant."""

import os
import sys
import uuid

from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table

from src.config import GROQ_MODEL_BENCHMARK, GROQ_MODEL_DEFAULT
from src.graph.workflow import ask_budget_rag

VALID_FILTERS = {"speech", "tax_memo", "budget_glance", "frbm"}


def _print_help(console: Console) -> None:
    console.print(
        Panel(
            "[bold]Commands:[/bold]\n"
            "  /filter <speech|tax_memo|budget_glance|frbm|all>  Filter retrieval by document\n"
            "  /model <20b|120b>                                 Switch Groq model\n"
            "  /sources                                          Show sources from last answer\n"
            "  /reset                                            Start a fresh conversation thread\n"
            "  /quit                                             Exit CLI",
            title="Union Budget 2026-27 RAG CLI",
            border_style="cyan",
        )
    )


def _print_sources(console: Console, sources: list[dict]) -> None:
    if not sources:
        console.print("[yellow]No sources from previous turn.[/yellow]")
        return
    table = Table(title="Retrieved Sources")
    table.add_column("#", justify="right")
    table.add_column("Score", justify="right", style="green")
    table.add_column("Doc Type", style="cyan")
    table.add_column("PDF Page", justify="right")
    table.add_column("Section", style="white")

    for i, s in enumerate(sources, start=1):
        table.add_row(
            str(i),
            f"{s['score']:.3f}",
            str(s["doc_type"]),
            str(s["page"]),
            str(s["section"])[:65],
        )
    console.print(table)


def main() -> int:
    load_dotenv()
    console = Console()

    if not os.getenv("GROQ_API_KEY"):
        console.print(
            "[red]Missing GROQ_API_KEY.[/red] Copy [bold].env.example[/bold] to [bold].env[/bold] "
            "and set your Groq API key before running the CLI."
        )
        return 1

    thread_id = f"cli-{uuid.uuid4().hex[:8]}"
    doc_filter: str | None = None
    model_name = GROQ_MODEL_DEFAULT
    last_sources: list[dict] = []

    _print_help(console)
    console.print(f"[dim]Thread: {thread_id} | Model: {model_name} | Filter: all[/dim]\n")

    while True:
        try:
            user_input = console.input("[bold green]You>[/bold green] ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Goodbye.[/dim]")
            break

        if not user_input:
            continue

        if user_input.startswith("/"):
            parts = user_input.split(maxsplit=1)
            cmd = parts[0].lower()
            arg = parts[1].strip() if len(parts) > 1 else ""

            if cmd in {"/quit", "/exit", "/q"}:
                console.print("[dim]Goodbye.[/dim]")
                break
            if cmd == "/help":
                _print_help(console)
            elif cmd == "/reset":
                thread_id = f"cli-{uuid.uuid4().hex[:8]}"
                last_sources = []
                console.print(f"[cyan]Started new conversation thread: {thread_id}[/cyan]")
            elif cmd == "/sources":
                _print_sources(console, last_sources)
            elif cmd == "/filter":
                if arg in {"", "all", "none"}:
                    doc_filter = None
                    console.print("[cyan]Filter cleared (searching all 4 documents).[/cyan]")
                elif arg in VALID_FILTERS:
                    doc_filter = arg
                    console.print(f"[cyan]Filter set to: {doc_filter}[/cyan]")
                else:
                    console.print(f"[red]Invalid filter. Choose from: {', '.join(sorted(VALID_FILTERS))} or all[/red]")
            elif cmd == "/model":
                if arg == "20b":
                    model_name = GROQ_MODEL_DEFAULT
                elif arg == "120b":
                    model_name = GROQ_MODEL_BENCHMARK
                else:
                    model_name = arg or GROQ_MODEL_DEFAULT
                console.print(f"[cyan]Switched model to: {model_name}[/cyan]")
            else:
                console.print("[red]Unknown command. Type /help for options.[/red]")
            continue

        with console.status("[cyan]Retrieving & generating...[/cyan]"):
            try:
                result = ask_budget_rag(
                    question=user_input,
                    thread_id=thread_id,
                    doc_type_filter=doc_filter,
                    model_name=model_name,
                )
            except Exception as exc:
                console.print(f"[red]Error:[/red] {exc}")
                continue

        last_sources = result["sources"]
        console.print(Panel(Markdown(result["answer"]), title=f"Budget RAG ({model_name})", border_style="blue"))
        cite_summary = ", ".join(f"{s['doc_type']} p.{s['page']}" for s in last_sources[:4])
        console.print(f"[dim]Top sources: {cite_summary} (type /sources for details)[/dim]\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())
