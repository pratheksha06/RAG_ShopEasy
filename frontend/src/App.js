import React, { useCallback, useEffect, useState } from "react";
import ChatPage from "./pages/ChatPage";
import AdminPage from "./pages/AdminPage";
import TaskManagementPage from "./pages/TaskManagementPage";
import { getHealthStatus } from "./services/api";

function App() {
  const [activeTab, setActiveTab] = useState("chat");
  const [health, setHealth] = useState(null);
  const [loggedInUser, setLoggedInUser] = useState(null);

  const refreshHealth = useCallback(async () => {
    try {
      const data = await getHealthStatus();
      setHealth(data);
    } catch {
      setHealth(null);
    }
  }, []);

  useEffect(() => {
    refreshHealth();
  }, [refreshHealth]);

  const handleLoginSuccess = (user) => {
    setLoggedInUser(user);
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600 text-base font-extrabold text-white shadow-sm">
              SE
            </div>
            <div>
              <h1 className="text-lg font-extrabold tracking-tight text-slate-900">
                ShopEasy Support
              </h1>
              <p className="text-xs text-slate-500">
                RAG Policy Assistant &amp; Task Management Portal
              </p>
            </div>
          </div>

          <nav className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setActiveTab("chat")}
              className={`rounded-xl px-4 py-2 text-sm font-semibold transition ${
                activeTab === "chat"
                  ? "bg-blue-600 text-white shadow-sm"
                  : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              Customer Chat
            </button>
            <button
              type="button"
              onClick={() => setActiveTab("admin")}
              className={`rounded-xl px-4 py-2 text-sm font-semibold transition ${
                activeTab === "admin"
                  ? "bg-blue-600 text-white shadow-sm"
                  : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              Policy Admin
            </button>
            <button
              type="button"
              onClick={() => setActiveTab("tasks")}
              className={`rounded-xl px-4 py-2 text-sm font-semibold transition ${
                activeTab === "tasks"
                  ? "bg-blue-600 text-white shadow-sm"
                  : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              Tasks &amp; Account
            </button>
          </nav>

          <div className="flex items-center gap-2 text-xs">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 font-semibold ring-1 ring-inset ${
                health?.status === "ok"
                  ? "bg-emerald-50 text-emerald-700 ring-emerald-200"
                  : "bg-amber-50 text-amber-700 ring-amber-200"
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  health?.status === "ok" ? "bg-emerald-500" : "bg-amber-500"
                }`}
              />
              {health?.status === "ok"
                ? `RAG Online (${health.indexed_documents} docs)`
                : "Connecting RAG..."}
            </span>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        {activeTab === "chat" && <ChatPage health={health} />}
        {activeTab === "admin" && (
          <AdminPage
            health={health}
            onKnowledgeBaseChanged={refreshHealth}
          />
        )}
        {activeTab === "tasks" && (
          <TaskManagementPage
            loggedInUser={loggedInUser}
            onLoginSuccess={handleLoginSuccess}
            onLogout={() => setLoggedInUser(null)}
          />
        )}
      </main>
    </div>
  );
}

export default App;
