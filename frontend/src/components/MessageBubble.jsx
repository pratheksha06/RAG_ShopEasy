import React from "react";
import SourceCard from "./SourceCard";

function MessageBubble({ message }) {
  const isUser = message.role === "user";
  const isNotFound =
    !isUser && message.content.trim() === "Information not found.";

  return (
    <div className={`flex w-full ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[88%] sm:max-w-[78%] rounded-2xl px-4 py-3 shadow-sm ${
          isUser
            ? "bg-blue-600 text-white rounded-br-sm"
            : message.isError
            ? "border border-red-200 bg-red-50 text-red-800 rounded-bl-sm"
            : "border border-slate-200 bg-white text-slate-800 rounded-bl-sm"
        }`}
      >
        <div className="mb-1 flex items-center justify-between gap-4 text-[11px] opacity-80">
          <span className="font-semibold">
            {isUser ? "You" : "ShopEasy Assistant"}
          </span>
          {message.timestamp && <span>{message.timestamp}</span>}
        </div>

        <div
          className={`whitespace-pre-line text-sm leading-relaxed ${
            isNotFound ? "font-semibold text-amber-700" : ""
          }`}
        >
          {message.content}
        </div>

        {!isUser && isNotFound && (
          <p className="mt-2 text-xs text-slate-500">
            No matching ShopEasy policy passage met the required grounding and
            similarity threshold.
          </p>
        )}

        {!isUser &&
          !message.isError &&
          Array.isArray(message.sources) &&
          message.sources.length > 0 && (
            <div className="mt-3 space-y-2 border-t border-slate-100 pt-3">
              <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
                <span className="font-semibold uppercase tracking-wide text-slate-600">
                  Policy Sources ({message.sources.length})
                </span>
                {typeof message.retrievalScore === "number" && (
                  <span>
                    Top Retrieval Score:{" "}
                    {(message.retrievalScore * 100).toFixed(1)}% (similarity, not
                    factual certainty)
                  </span>
                )}
              </div>
              {message.sources.map((src, idx) => (
                <SourceCard
                  key={`${src.document_id}-${src.page_number}-${idx}`}
                  source={src}
                />
              ))}
            </div>
          )}

        {!isUser && message.responseTimeMs !== undefined && (
          <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[10px] text-slate-400">
            <span>Mode: {message.providerUsed || "rag"}</span>
            <span>{message.responseTimeMs} ms</span>
          </div>
        )}
      </div>
    </div>
  );
}

export default MessageBubble;
