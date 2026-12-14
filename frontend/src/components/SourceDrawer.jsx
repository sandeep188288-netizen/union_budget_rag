import { ExternalLink, FileText, X } from "lucide-react";

export default function SourceDrawer({
  isOpen,
  onClose,
  sources,
  highlightedCitation,
}) {
  if (!isOpen) return null;

  return (
    <>
      <div
        className="fixed inset-0 z-40 bg-ink/30"
        onClick={onClose}
        aria-hidden="true"
      />
      <aside className="fixed inset-y-0 right-0 z-50 w-full sm:w-96 bg-paper border-l border-border flex flex-col">
        <div className="flex items-center justify-between px-4 py-3.5 border-b border-border bg-surface">
          <div className="flex items-center gap-2 min-w-0">
            <FileText className="w-4 h-4 text-accent shrink-0" />
            <h3 className="font-serif text-base font-medium text-ink truncate">
              Retrieved Sources ({sources.length})
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1 text-muted hover:text-ink rounded"
            aria-label="Close sources"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-3">
          {sources.length === 0 ? (
            <p className="text-sm text-muted">No sources for this message.</p>
          ) : (
            sources.map((src, idx) => {
              const isHighlighted =
                highlightedCitation &&
                src.doc_type === highlightedCitation.docType &&
                Number(src.page) === Number(highlightedCitation.page);

              const pdfLink = src.source_url
                ? `${src.source_url}#page=${src.page}`
                : "";

              return (
                <div
                  key={`${src.doc_type}-${src.page}-${idx}`}
                  className={`p-3.5 rounded-md border text-sm ${
                    isHighlighted
                      ? "bg-surface border-accent"
                      : "bg-paper border-border"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 mb-1.5">
                    <span className="font-mono text-xs font-medium text-accent">
                      {src.doc_type} · p.{src.page}
                    </span>
                    <span className="font-mono text-xs text-muted">
                      score {(src.score * 100).toFixed(0)}%
                    </span>
                  </div>

                  {src.section && (
                    <p className="text-xs font-medium text-ink mb-1.5 break-words">
                      {src.section}
                    </p>
                  )}

                  <p className="text-xs text-muted leading-relaxed break-words">
                    {src.snippet}
                  </p>

                  {pdfLink && (
                    <a
                      href={pdfLink}
                      target="_blank"
                      rel="noreferrer"
                      className="mt-2.5 inline-flex items-center gap-1 text-xs font-medium text-accent hover:underline"
                    >
                      <span>Open official PDF page</span>
                      <ExternalLink className="w-3 h-3" />
                    </a>
                  )}
                </div>
              );
            })
          )}
        </div>
      </aside>
    </>
  );
}
