import { Github, Linkedin, Menu, PanelRightOpen } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  fetchDocuments,
  fetchHealth,
  resetConversation,
  sendChatMessage,
} from "./api/client";
import ChatInput from "./components/ChatInput";
import MessageList from "./components/MessageList";
import Sidebar from "./components/Sidebar";
import SourceDrawer from "./components/SourceDrawer";
import useVoiceRecorder from "./hooks/useVoiceRecorder";

function makeLocalThreadId() {
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return `web-${crypto.randomUUID().slice(0, 8)}`;
  }
  return `web-${Date.now().toString(36)}`;
}

export default function App() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [documents, setDocuments] = useState([]);
  const [health, setHealth] = useState(null);
  const [docFilter, setDocFilter] = useState("");
  const [model, setModel] = useState("20b");

  const [conversations, setConversations] = useState(() => [
    { threadId: makeLocalThreadId(), title: "New conversation", messages: [] },
  ]);
  const [activeThreadId, setActiveThreadId] = useState(
    () => conversations[0].threadId
  );

  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  const [drawerOpen, setDrawerOpen] = useState(false);
  const [drawerSources, setDrawerSources] = useState([]);
  const [highlightedCitation, setHighlightedCitation] = useState(null);

  const inFlightRef = useRef(false);

  const handleVoiceTranscript = useCallback((transcript) => {
    setInput((prev) => (prev.trim() ? `${prev.trim()} ${transcript}` : transcript));
  }, []);

  const { isRecording, isTranscribing, toggleRecording } = useVoiceRecorder({
    onTranscript: handleVoiceTranscript,
    onError: setError,
  });

  useEffect(() => {
    fetchHealth().then(setHealth).catch(() => setHealth({ status: "offline" }));
    fetchDocuments().then(setDocuments).catch(() => {});
  }, []);

  const activeConv =
    conversations.find((c) => c.threadId === activeThreadId) || conversations[0];
  const messages = activeConv?.messages || [];

  const latestAssistantSources =
    [...messages].reverse().find((m) => m.role === "assistant" && m.sources?.length)
      ?.sources || [];

  const handleOpenSources = (sources, citation) => {
    setDrawerSources(sources || []);
    setHighlightedCitation(citation || null);
    setDrawerOpen(true);
  };

  const handleNewChat = async () => {
    if (inFlightRef.current) return;
    setError("");
    let newId = makeLocalThreadId();
    try {
      const res = await resetConversation();
      if (res?.thread_id) newId = res.thread_id;
    } catch {
      // Fallback to local thread ID if backend is temporarily unreachable
    }
    setConversations((prev) => [
      { threadId: newId, title: "New conversation", messages: [] },
      ...prev,
    ]);
    setActiveThreadId(newId);
    setDrawerOpen(false);
  };

  const handleSend = async (overrideQuestion) => {
    const question = (overrideQuestion ?? input).trim();
    if (!question || inFlightRef.current) return;

    inFlightRef.current = true;
    setIsLoading(true);
    setError("");
    if (!overrideQuestion) setInput("");

    const targetThreadId = activeConv.threadId;

    setConversations((prev) =>
      prev.map((c) => {
        if (c.threadId !== targetThreadId) return c;
        const isFirst = c.messages.length === 0;
        return {
          ...c,
          title: isFirst ? question.slice(0, 42) : c.title,
          messages: [...c.messages, { role: "user", content: question }],
        };
      })
    );

    try {
      const res = await sendChatMessage({
        question,
        threadId: targetThreadId,
        docTypeFilter: docFilter,
        model,
      });

      setConversations((prev) =>
        prev.map((c) => {
          if (c.threadId !== targetThreadId) return c;
          return {
            ...c,
            messages: [
              ...c.messages,
              {
                role: "assistant",
                content: res.answer,
                sources: res.sources || [],
                citationCheck: res.citation_check,
              },
            ],
          };
        })
      );
    } catch (err) {
      setError(err.message || "Failed to get response.");
    } finally {
      inFlightRef.current = false;
      setIsLoading(false);
    }
  };

  return (
    <div className="h-screen w-full bg-paper text-ink flex overflow-hidden">
      <Sidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        documents={documents}
        docFilter={docFilter}
        onDocFilterChange={setDocFilter}
        model={model}
        onModelChange={setModel}
        conversations={conversations}
        activeThreadId={activeConv.threadId}
        onSelectThread={(id) => {
          setActiveThreadId(id);
          setError("");
        }}
        onNewChat={handleNewChat}
        health={health}
      />

      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-14 shrink-0 border-b border-border bg-paper px-3 sm:px-5 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2.5 min-w-0">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="p-1.5 text-muted hover:text-ink rounded-md border border-border lg:hidden shrink-0"
              aria-label="Open menu"
            >
              <Menu className="w-4 h-4" />
            </button>
            <h1 className="font-serif text-base sm:text-lg font-medium text-ink truncate">
              Union Budget 2026–27 Research Desk
            </h1>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <a
              href="https://github.com/sandeep188288-netizen/union_budget_rag"
              target="_blank"
              rel="noreferrer"
              className="hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1.5 text-xs font-medium border border-border rounded-md bg-paper hover:border-accent text-ink transition-colors"
              aria-label="GitHub Repository"
              title="View GitHub Repository"
            >
              <Github className="w-3.5 h-3.5 text-accent" />
              <span className="hidden md:inline">GitHub</span>
            </a>
            <a
              href="https://www.linkedin.com/in/sandeep-kushwaha-266447379/"
              target="_blank"
              rel="noreferrer"
              className="hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1.5 text-xs font-medium border border-border rounded-md bg-paper hover:border-accent text-ink transition-colors"
              aria-label="LinkedIn Profile"
              title="Connect on LinkedIn"
            >
              <Linkedin className="w-3.5 h-3.5 text-accent" />
              <span className="hidden md:inline">LinkedIn</span>
            </a>
            <button
              type="button"
              onClick={() => handleOpenSources(latestAssistantSources, null)}
              disabled={latestAssistantSources.length === 0}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-xs font-medium border border-border rounded-md bg-surface hover:border-accent disabled:opacity-40 text-ink shrink-0"
            >
              <PanelRightOpen className="w-3.5 h-3.5 text-accent" />
              <span className="hidden sm:inline">Sources</span>
              {latestAssistantSources.length > 0 && (
                <span className="font-mono text-accent">
                  ({latestAssistantSources.length})
                </span>
              )}
            </button>
          </div>
        </header>

        <MessageList
          messages={messages}
          isLoading={isLoading}
          error={error}
          onSelectStarter={(q) => handleSend(q)}
          onOpenSources={handleOpenSources}
        />

        <ChatInput
          value={input}
          onChange={setInput}
          onSubmit={() => handleSend()}
          disabled={isLoading}
          docFilter={docFilter}
          model={model}
          isRecording={isRecording}
          isTranscribing={isTranscribing}
          onToggleVoice={toggleRecording}
        />
      </div>

      <SourceDrawer
        isOpen={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        sources={drawerSources}
        highlightedCitation={highlightedCitation}
      />
    </div>
  );
}
