import React, { useCallback, useEffect, useState } from "react";
import DocumentUpload from "../components/DocumentUpload";
import {
  deleteDocument,
  listDocuments,
  uploadDocument,
} from "../services/api";

function AdminPage({ health, onKnowledgeBaseChanged }) {
  const [documents, setDocuments] = useState([]);
  const [totalChunks, setTotalChunks] = useState(0);
  const [loadingDocs, setLoadingDocs] = useState(true);
  const [error, setError] = useState("");

  const fetchDocuments = useCallback(async () => {
    setLoadingDocs(true);
    setError("");
    try {
      const data = await listDocuments();
      setDocuments(data.documents || []);
      setTotalChunks(data.total_chunks || 0);
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
          "Unable to load documents from backend API."
      );
    } finally {
      setLoadingDocs(false);
    }
  }, []);

  useEffect(() => {
    fetchDocuments();
  }, [fetchDocuments]);

  const handleUpload = async (file, onProgress) => {
    const res = await uploadDocument(file, onProgress);
    await fetchDocuments();
    if (onKnowledgeBaseChanged) onKnowledgeBaseChanged();
    return res;
  };

  const handleDelete = async (documentId) => {
    const res = await deleteDocument(documentId);
    await fetchDocuments();
    if (onKnowledgeBaseChanged) onKnowledgeBaseChanged();
    return res;
  };

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <p className="text-xs font-medium text-slate-500">
            Indexed Documents
          </p>
          <p className="mt-1 text-2xl font-bold text-slate-900">
            {documents.length}
          </p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <p className="text-xs font-medium text-slate-500">FAISS Vectors</p>
          <p className="mt-1 text-2xl font-bold text-slate-900">
            {totalChunks}
          </p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <p className="text-xs font-medium text-slate-500">
            Similarity Threshold
          </p>
          <p className="mt-1 text-2xl font-bold text-blue-600">
            {health?.similarity_threshold ?? 0.38}
          </p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <p className="text-xs font-medium text-slate-500">LLM Mode</p>
          <p className="mt-1 text-lg font-bold text-slate-900 capitalize">
            {health?.llm_provider || "extractive"}
          </p>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <DocumentUpload
        documents={documents}
        loadingDocs={loadingDocs}
        onUpload={handleUpload}
        onDelete={handleDelete}
        onRefresh={fetchDocuments}
      />
    </div>
  );
}

export default AdminPage;
