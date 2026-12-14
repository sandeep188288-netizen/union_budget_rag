import {
  AlertCircle,
  BookOpen,
  FileSearch,
  Loader2,
} from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const STARTER_QUESTIONS = [
  "What is the fiscal deficit target and nominal GDP growth for 2026–27?",
  "Compare total expenditure and capital expenditure in 2026–27 BE.",
  "What changes are proposed in basic customs duty for personal imports?",
  "What are the proposed TCS rate changes on LRS and sale of minerals?",
];

function extractCitationBadges(text) {
  const matches = [...text.matchAll(/\[([a-z_]+),\s*p\.?\s*(\d+)\]/gi)];
  const seen = new Set();
  const badges = [];
  for (const m of matches) {
    const docType = m[1].toLowerCase();
    const page = Number(m[2]);
    const key = `${docType}:${page}`;
    if (!seen.has(key)) {
      seen.add(key);
      badges.push({ docType, page, label: `${docType}, p.${page}` });
    }
  }
  return badges;
}

export default function MessageList({
  messages,
  isLoading,
  error,
  onSelectStarter,
  onOpenSources,
}) {
  if (messages.length === 0 && !isLoading) {
    return (
      <div className="flex-1 overflow-y-auto px-4 py-8 sm:px-6 flex items-center justify-center">
        <div className="w-full max-w-2xl">
          <div className="flex items-center gap-2 text-accent mb-2">
            <BookOpen className="w-4 h-4 shrink-0" />
            <span className="text-xs font-medium uppercase tracking-wider">
              Indian Union Budget 2026–27
            </span>
          </div>
          <h2 className="font-serif text-2xl sm:text-3xl font-medium text-ink">
            Fiscal Policy &amp; Budget Research Desk
          </h2>
          <p className="mt-2 text-sm text-muted leading-relaxed">
            Ask grounded questions across the Budget Speech, Tax Memorandum,
            Budget at a Glance, and FRBM Statements with page-level citations.
          </p>

          <div className="mt-6 grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            {STARTER_QUESTIONS.map((q) => (
              <button
                key={q}
                type="button"
                onClick={() => onSelectStarter(q)}
                className="text-left p-3.5 text-sm bg-surface hover:bg-paper border border-border rounded-md text-ink transition-colors"
              >
                {q}
              </button>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto px-3 py-5 sm:px-6">
      <div className="max-w-3xl mx-auto space-y-5">
        {messages.map((msg, idx) => {
          if (msg.role === "user") {
            return (
              <div key={idx} className="flex justify-end">
                <div className="max-w-[90%] sm:max-w-[80%] px-4 py-2.5 bg-surface border border-border rounded-lg text-sm text-ink break-words">
                  {msg.content}
                </div>
              </div>
            );
          }

          const badges = extractCitationBadges(msg.content || "");
          const sources = msg.sources || [];

          return (
            <article
              key={idx}
              className="bg-paper border border-border rounded-lg p-4 sm:p-5 min-w-0"
            >
              <div className="editorial-prose text-sm text-ink leading-relaxed overflow-x-auto break-words">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {msg.content}
                </ReactMarkdown>
              </div>

              {(badges.length > 0 || sources.length > 0) && (
                <div className="mt-4 pt-3 border-t border-border flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-1.5 min-w-0">
                    {badges.map((b) => (
                      <button
                        key={b.label}
                        type="button"
                        onClick={() => onOpenSources(sources, b)}
                        className="px-2 py-0.5 text-xs font-mono bg-surface hover:border-accent border border-border rounded text-accent transition-colors"
                      >
                        {b.label}
                      </button>
                    ))}
                  </div>

                  {sources.length > 0 && (
                    <button
                      type="button"
                      onClick={() => onOpenSources(sources, null)}
                      className="inline-flex items-center gap-1.5 text-xs font-medium text-muted hover:text-ink shrink-0"
                    >
                      <FileSearch className="w-3.5 h-3.5" />
                      <span>View {sources.length} sources</span>
                    </button>
                  )}
                </div>
              )}
            </article>
          );
        })}

        {isLoading && (
          <div className="flex items-center gap-2.5 p-4 bg-surface border border-border rounded-lg text-sm text-muted">
            <Loader2 className="w-4 h-4 animate-spin text-accent shrink-0" />
            <span>Retrieving Budget 2026–27 passages and generating answer...</span>
          </div>
        )}

        {error && (
          <div className="flex items-start gap-2.5 p-3.5 bg-paper border border-accent rounded-lg text-sm text-accent">
            <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" />
            <span className="break-words min-w-0">{error}</span>
          </div>
        )}
      </div>
    </div>
  );
}
