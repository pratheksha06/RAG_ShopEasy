import React, { useState } from "react";
import ChatWindow from "../components/ChatWindow";
import { sendChatQuestion } from "../services/api";

const WELCOME_MESSAGE = {
  id: "welcome-msg",
  role: "assistant",
  content:
    "Hello! I am ShopEasy's AI Customer Support Assistant. Ask me anything about refunds, returns, replacements, delivery timelines, order cancellations, warranty claims, or payment issues. All answers are strictly grounded in ShopEasy's uploaded policy documents.",
  sources: [],
  timestamp: new Date().toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  }),
};

function ChatPage({ health }) {
  const [messages, setMessages] = useState([WELCOME_MESSAGE]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSendQuestion = async (questionText) => {
    const trimmed = questionText.trim();
    if (!trimmed || loading) return;

    setError("");
    const userMessage = {
      id: `user-${Date.now()}`,
      role: "user",
      content: trimmed,
      timestamp: new Date().toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
      }),
    };

    setMessages((prev) => [...prev, userMessage]);
    setLoading(true);

    try {
      const data = await sendChatQuestion(trimmed);
      const assistantMessage = {
        id: `bot-${Date.now()}`,
        role: "assistant",
        content: data.answer || "Information not found.",
        sources: data.sources || [],
        retrievalScore: data.retrieval_score,
        providerUsed: data.provider_used,
        responseTimeMs: data.response_time_ms,
        timestamp: new Date().toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        }),
      };
      setMessages((prev) => [...prev, assistantMessage]);
    } catch (err) {
      const detail =
        err?.response?.data?.detail ||
        "Unable to reach ShopEasy Support API. Please ensure Spring Boot (8080) and RAG service (8000) are running.";
      setError(detail);
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: "assistant",
          isError: true,
          content: detail,
          sources: [],
          timestamp: new Date().toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit",
          }),
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleClearChat = () => {
    setError("");
    setMessages([
      {
        ...WELCOME_MESSAGE,
        id: `welcome-${Date.now()}`,
        timestamp: new Date().toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        }),
      },
    ]);
  };

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      <div className="space-y-4 lg:col-span-4">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center gap-2">
            <span className="inline-flex h-8 w-8 items-center justify-center rounded-xl bg-blue-600 text-sm font-bold text-white">
              SE
            </span>
            <div>
              <h2 className="text-base font-bold text-slate-900">
                Strict RAG Grounding
              </h2>
              <p className="text-xs text-slate-500">
                Zero-Hallucination Policy Engine
              </p>
            </div>
          </div>

          <ul className="mt-4 space-y-2.5 text-xs text-slate-600">
            <li className="flex items-start gap-2">
              <span className="mt-0.5 h-2 w-2 shrink-0 rounded-full bg-emerald-500" />
              <span>
                Retrieves top policy passages using{" "}
                <strong>all-MiniLM-L6-v2</strong> + <strong>FAISS</strong>.
              </span>
            </li>
            <li className="flex items-start gap-2">
              <span className="mt-0.5 h-2 w-2 shrink-0 rounded-full bg-blue-500" />
              <span>
                Applies configurable similarity threshold (
                <strong>{health?.similarity_threshold ?? 0.38}</strong>) and
                backend verification.
              </span>
            </li>
            <li className="flex items-start gap-2">
              <span className="mt-0.5 h-2 w-2 shrink-0 rounded-full bg-amber-500" />
              <span>
                Responds with exact{" "}
                <code className="rounded bg-slate-100 px-1 py-0.5 font-semibold text-slate-800">
                  Information not found.
                </code>{" "}
                when policy evidence is absent or conflicting.
              </span>
            </li>
          </ul>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
            Supported Policy Areas
          </h3>
          <div className="mt-3 grid grid-cols-2 gap-2 text-xs font-medium text-slate-700">
            <div className="rounded-lg bg-slate-50 px-3 py-2 border border-slate-100">
              Refund Policy
            </div>
            <div className="rounded-lg bg-slate-50 px-3 py-2 border border-slate-100">
              Returns &amp; Replacements
            </div>
            <div className="rounded-lg bg-slate-50 px-3 py-2 border border-slate-100">
              Delivery &amp; Shipping
            </div>
            <div className="rounded-lg bg-slate-50 px-3 py-2 border border-slate-100">
              Order Cancellation
            </div>
            <div className="rounded-lg bg-slate-50 px-3 py-2 border border-slate-100">
              Warranty Claims
            </div>
            <div className="rounded-lg bg-slate-50 px-3 py-2 border border-slate-100">
              Payment &amp; Billing
            </div>
          </div>
          <p className="mt-3 text-[11px] text-slate-400">
            Preloaded policies are demonstration samples. Admins can upload or
            remove documents anytime in the Admin tab.
          </p>
        </div>
      </div>

      <div className="lg:col-span-8">
        <ChatWindow
          messages={messages}
          loading={loading}
          error={error}
          onSendQuestion={handleSendQuestion}
          onClearChat={handleClearChat}
        />
      </div>
    </div>
  );
}

export default ChatPage;
