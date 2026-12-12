import React, { useEffect, useRef } from "react";
import MessageBubble from "./MessageBubble";
import ChatInput from "./ChatInput";

const SUGGESTED_QUESTIONS = [
  "What is the refund policy?",
  "Can I return a damaged product?",
  "How can I cancel my order?",
  "How long does delivery take?",
  "What is the warranty period?",
  "What should I do if my payment fails?",
];

function ChatWindow({
  messages,
  loading,
  error,
  onSendQuestion,
  onClearChat,
}) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  return (
    <div className="flex h-[640px] flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 bg-slate-50 px-4 py-3 sm:px-6">
        <div>
          <h2 className="text-base font-bold text-slate-900">
            ShopEasy Support Assistant
          </h2>
          <p className="text-xs text-slate-500">
            Answers strictly from indexed ShopEasy policy documents.
          </p>
        </div>
        <button
          type="button"
          onClick={onClearChat}
          disabled={loading}
          className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-100 disabled:opacity-50"
        >
          Clear Conversation
        </button>
      </div>

      <div className="border-b border-slate-100 bg-blue-50/50 px-4 py-2.5 sm:px-6">
        <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
          Suggested Questions
        </p>
        <div className="flex flex-wrap gap-1.5">
          {SUGGESTED_QUESTIONS.map((q) => (
            <button
              key={q}
              type="button"
              disabled={loading}
              onClick={() => onSendQuestion(q)}
              className="rounded-full border border-blue-200 bg-white px-3 py-1 text-xs font-medium text-blue-700 transition hover:bg-blue-600 hover:text-white disabled:opacity-50"
            >
              {q}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div className="mx-4 mt-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          {error}
        </div>
      )}

      <div className="flex-1 space-y-4 overflow-y-auto bg-slate-50/60 p-4 sm:p-6">
        {messages.map((msg) => (
          <MessageBubble key={msg.id} message={msg} />
        ))}

        {loading && (
          <div className="flex justify-start">
            <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-600 shadow-sm">
              <span className="h-2.5 w-2.5 animate-pulse rounded-full bg-blue-600" />
              <span>Searching policy documents and verifying context...</span>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <ChatInput onSend={onSendQuestion} disabled={loading} />
    </div>
  );
}

export default ChatWindow;
