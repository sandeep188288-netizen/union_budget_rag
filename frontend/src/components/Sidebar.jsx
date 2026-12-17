import {
  BookOpen,
  Cpu,
  ExternalLink,
  FileText,
  Github,
  Linkedin,
  MessageSquare,
  Plus,
  X,
} from "lucide-react";

const GITHUB_URL = "https://github.com/sandeep188288-netizen/union_budget_rag";
const LINKEDIN_URL = "https://www.linkedin.com/in/sandeep-kushwaha-266447379/";

const FALLBACK_DOCS = [
  { doc_type: "speech", title: "Budget Speech (2026-27)" },
  { doc_type: "tax_memo", title: "Memorandum Explaining Finance Bill" },
  { doc_type: "budget_glance", title: "Budget at a Glance (Complete)" },
  { doc_type: "frbm", title: "FRBM / Fiscal Policy Statements" },
];

export default function Sidebar({
  isOpen,
  onClose,
  documents,
  docFilter,
  onDocFilterChange,
  model,
  onModelChange,
  conversations,
  activeThreadId,
  onSelectThread,
  onNewChat,
  health,
}) {
  const docList = documents.length > 0 ? documents : FALLBACK_DOCS;

  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-30 bg-ink/30 lg:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 w-72 max-w-[85vw] bg-surface border-r border-border flex flex-col transition-transform duration-200 lg:static lg:translate-x-0 ${
          isOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between px-4 py-3.5 border-b border-border">
          <div className="flex items-center gap-2 min-w-0">
            <BookOpen className="w-4 h-4 text-accent shrink-0" />
            <span className="font-serif text-base font-medium text-ink truncate">
              Budget 2026–27
            </span>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1 text-muted hover:text-ink rounded lg:hidden"
            aria-label="Close sidebar"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-3 border-b border-border">
          <button
            type="button"
            onClick={() => {
              onNewChat();
              onClose();
            }}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 text-sm font-medium text-paper bg-accent hover:bg-accent-hover rounded-md transition-colors"
          >
            <Plus className="w-4 h-4" />
            <span>New Conversation</span>
          </button>
        </div>

        <div className="p-3 space-y-4 border-b border-border">
          <div>
            <label
              htmlFor="doc-filter"
              className="flex items-center gap-1.5 text-xs font-medium uppercase tracking-wider text-muted mb-1.5"
            >
              <FileText className="w-3.5 h-3.5" />
              <span>Document Scope</span>
            </label>
            <select
              id="doc-filter"
              value={docFilter}
              onChange={(e) => onDocFilterChange(e.target.value)}
              className="w-full px-2.5 py-1.5 text-sm bg-paper border border-border rounded-md text-ink focus:outline-none focus:border-accent"
            >
              <option value="">All 4 Budget Documents</option>
              {docList.map((d) => (
                <option key={d.doc_type} value={d.doc_type}>
                  {d.title}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="model-select"
              className="flex items-center gap-1.5 text-xs font-medium uppercase tracking-wider text-muted mb-1.5"
            >
              <Cpu className="w-3.5 h-3.5" />
              <span>Model</span>
            </label>
            <select
              id="model-select"
              value={model}
              onChange={(e) => onModelChange(e.target.value)}
              className="w-full px-2.5 py-1.5 text-sm bg-paper border border-border rounded-md text-ink focus:outline-none focus:border-accent"
            >
              <option value="20b">GPT-OSS 20B (Default)</option>
              <option value="120b">GPT-OSS 120B (Advanced)</option>
            </select>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-3">
          <p className="text-xs font-medium uppercase tracking-wider text-muted mb-2">
            Conversations
          </p>
          {conversations.length === 0 ? (
            <p className="text-xs text-muted">No conversations yet.</p>
          ) : (
            <ul className="space-y-1">
              {conversations.map((conv) => {
                const active = conv.threadId === activeThreadId;
                return (
                  <li key={conv.threadId}>
                    <button
                      type="button"
                      onClick={() => {
                        onSelectThread(conv.threadId);
                        onClose();
                      }}
                      className={`w-full flex items-center gap-2 px-2.5 py-2 text-left text-sm rounded-md border transition-colors ${
                        active
                          ? "bg-paper border-border text-ink font-medium"
                          : "border-transparent text-muted hover:text-ink hover:bg-paper/60"
                      }`}
                    >
                      <MessageSquare className="w-3.5 h-3.5 shrink-0" />
                      <span className="truncate">{conv.title}</span>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </div>

        <div className="px-4 py-3 border-t border-border space-y-2.5">
          <div className="flex items-center justify-between text-xs text-muted">
            <span>Index Status</span>
            <span className="font-mono text-ink">
              {health?.status === "ok"
                ? `${health.indexed_vectors} vectors`
                : "Offline"}
            </span>
          </div>

          <div className="pt-2 border-t border-border flex items-center gap-2">
            <a
              href={GITHUB_URL}
              target="_blank"
              rel="noreferrer"
              className="flex-1 inline-flex items-center justify-center gap-1.5 px-2.5 py-1.5 text-xs font-medium text-ink bg-paper border border-border hover:border-accent rounded-md transition-colors"
            >
              <Github className="w-3.5 h-3.5 text-accent shrink-0" />
              <span>GitHub</span>
              <ExternalLink className="w-3 h-3 text-muted shrink-0" />
            </a>
            <a
              href={LINKEDIN_URL}
              target="_blank"
              rel="noreferrer"
              className="flex-1 inline-flex items-center justify-center gap-1.5 px-2.5 py-1.5 text-xs font-medium text-ink bg-paper border border-border hover:border-accent rounded-md transition-colors"
            >
              <Linkedin className="w-3.5 h-3.5 text-accent shrink-0" />
              <span>LinkedIn</span>
              <ExternalLink className="w-3 h-3 text-muted shrink-0" />
            </a>
          </div>
        </div>
      </aside>
    </>
  );
}
