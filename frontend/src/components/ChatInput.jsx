import { Loader2, Mic, Send, Square } from "lucide-react";

export default function ChatInput({
  value,
  onChange,
  onSubmit,
  disabled,
  docFilter,
  model,
  isRecording,
  isTranscribing,
  onToggleVoice,
}) {
  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (!disabled && !isRecording && !isTranscribing && value.trim()) {
        onSubmit();
      }
    }
  };

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        if (!disabled && !isRecording && !isTranscribing && value.trim()) {
          onSubmit();
        }
      }}
      className="border-t border-border bg-paper px-3 py-3 sm:px-6"
    >
      <div className="max-w-3xl mx-auto">
        <div className="flex items-end gap-2 bg-surface border border-border rounded-lg p-2 focus-within:border-accent">
          <textarea
            rows={1}
            value={value}
            onChange={(e) => onChange(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={
              isRecording
                ? "Listening... click stop when finished"
                : isTranscribing
                  ? "Transcribing voice..."
                  : "Ask about Union Budget 2026–27..."
            }
            disabled={disabled || isTranscribing}
            className="flex-1 min-w-0 resize-none bg-transparent px-2 py-1.5 text-sm text-ink placeholder:text-muted focus:outline-none max-h-36"
          />

          <button
            type="button"
            onClick={onToggleVoice}
            disabled={disabled || isTranscribing}
            className={`p-2 rounded-md border shrink-0 transition-colors ${
              isRecording
                ? "bg-accent text-paper border-accent"
                : "bg-paper text-ink border-border hover:border-accent disabled:opacity-40"
            }`}
            aria-label={isRecording ? "Stop recording" : "Start voice input"}
            title={isRecording ? "Stop recording" : "Voice input (EN / HI / Hinglish)"}
          >
            {isTranscribing ? (
              <Loader2 className="w-4 h-4 animate-spin text-accent" />
            ) : isRecording ? (
              <Square className="w-4 h-4" />
            ) : (
              <Mic className="w-4 h-4" />
            )}
          </button>

          <button
            type="submit"
            disabled={disabled || isRecording || isTranscribing || !value.trim()}
            className="p-2 rounded-md bg-accent hover:bg-accent-hover disabled:opacity-40 text-paper shrink-0 transition-colors"
            aria-label="Send question"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>

        <div className="mt-1.5 flex flex-wrap items-center justify-between gap-2 text-xs text-muted px-1">
          <span>
            Model:{" "}
            <strong className="font-medium text-ink">
              {model === "120b" ? "GPT-OSS 120B" : "GPT-OSS 20B"}
            </strong>
          </span>
          <span>
            {isRecording ? (
              <strong className="font-medium text-accent">Recording audio...</strong>
            ) : isTranscribing ? (
              <strong className="font-medium text-accent">Transcribing...</strong>
            ) : (
              <>
                Scope:{" "}
                <strong className="font-medium text-ink">
                  {docFilter || "All 4 documents"}
                </strong>
              </>
            )}
          </span>
        </div>
      </div>
    </form>
  );
}
