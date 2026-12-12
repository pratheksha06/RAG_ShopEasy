import React, { useRef, useState } from "react";

function DocumentUpload({
  documents,
  loadingDocs,
  onUpload,
  onDelete,
  onRefresh,
}) {
  const fileInputRef = useRef(null);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [deletingId, setDeletingId] = useState(null);
  const [feedback, setFeedback] = useState(null);

  const handleFileSelected = async (file) => {
    if (!file) return;
    const lowerName = file.name.toLowerCase();
    if (
      !lowerName.endsWith(".pdf") &&
      !lowerName.endsWith(".docx") &&
      !lowerName.endsWith(".txt")
    ) {
      setFeedback({
        type: "error",
        text: "Unsupported file type. Please upload a PDF, DOCX, or TXT file.",
      });
      return;
    }

    setUploading(true);
    setUploadProgress(0);
    setFeedback(null);
    try {
      const result = await onUpload(file, (evt) => {
        if (evt.total) {
          setUploadProgress(Math.round((evt.loaded * 100) / evt.total));
        }
      });
      setFeedback({
        type: "success",
        text:
          result?.message ||
          `Document '${file.name}' uploaded and indexed successfully.`,
      });
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    } catch (err) {
      const detail =
        err?.response?.data?.detail ||
        err?.message ||
        "Failed to upload document.";
      setFeedback({ type: "error", text: detail });
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  };

  const handleDelete = async (doc) => {
    setDeletingId(doc.document_id);
    setFeedback(null);
    try {
      const res = await onDelete(doc.document_id);
      setFeedback({
        type: "success",
        text: res?.message || `Removed '${doc.filename}' from vector database.`,
      });
    } catch (err) {
      const detail =
        err?.response?.data?.detail ||
        err?.message ||
        "Failed to delete document.";
      setFeedback({ type: "error", text: detail });
    } finally {
      setDeletingId(null);
    }
  };

  const formatBytes = (bytes) => {
    if (!bytes && bytes !== 0) return "-";
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-lg font-bold text-slate-900">
              Upload Policy Document
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              Upload PDF, DOCX, or TXT policy files. Files are automatically
              extracted, chunked, embedded with{" "}
              <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs">
                all-MiniLM-L6-v2
              </code>
              , and indexed in FAISS.
            </p>
          </div>
          <button
            type="button"
            onClick={onRefresh}
            disabled={loadingDocs}
            className="rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            {loadingDocs ? "Refreshing..." : "Refresh List"}
          </button>
        </div>

        <div className="mt-5 flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 p-6 text-center transition hover:border-blue-400">
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.docx,.txt"
            disabled={uploading}
            onChange={(e) => handleFileSelected(e.target.files?.[0])}
            className="hidden"
            id="policy-file-upload"
          />
          <label
            htmlFor="policy-file-upload"
            className={`cursor-pointer rounded-xl px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition ${
              uploading
                ? "bg-slate-400 cursor-not-allowed"
                : "bg-blue-600 hover:bg-blue-700"
            }`}
          >
            {uploading
              ? `Indexing (${uploadProgress}%)...`
              : "Choose PDF, DOCX, or TXT File"}
          </label>
          <p className="mt-2 text-xs text-slate-500">
            Maximum file size: 10 MB. Duplicate filenames or duplicate file
            contents are blocked automatically.
          </p>
        </div>

        {feedback && (
          <div
            className={`mt-4 rounded-xl border px-4 py-3 text-sm ${
              feedback.type === "error"
                ? "border-red-200 bg-red-50 text-red-700"
                : "border-emerald-200 bg-emerald-50 text-emerald-800"
            }`}
          >
            {feedback.text}
          </div>
        )}
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white shadow-sm overflow-hidden">
        <div className="border-b border-slate-200 bg-slate-50 px-6 py-4">
          <h3 className="text-base font-bold text-slate-900">
            Indexed Policy Documents ({documents.length})
          </h3>
        </div>

        {loadingDocs ? (
          <div className="p-6 text-sm text-slate-500">
            Loading indexed policy documents...
          </div>
        ) : documents.length === 0 ? (
          <div className="p-6 text-sm text-slate-500">
            No policy documents are currently indexed. Upload a document above
            to enable customer support Q&amp;A.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
              <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-6 py-3">Document Name</th>
                  <th className="px-4 py-3">Format</th>
                  <th className="px-4 py-3">Chunks</th>
                  <th className="px-4 py-3">Size</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-6 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-white">
                {documents.map((doc) => (
                  <tr key={doc.document_id} className="hover:bg-slate-50/70">
                    <td className="px-6 py-3.5 font-medium text-slate-900">
                      <div className="flex flex-wrap items-center gap-2">
                        <span>{doc.filename}</span>
                        {doc.is_sample && (
                          <span className="rounded-full bg-indigo-50 px-2 py-0.5 text-[11px] font-medium text-indigo-700 ring-1 ring-inset ring-indigo-200">
                            Demo Policy
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-3.5 uppercase text-xs font-semibold text-slate-600">
                      {doc.file_type}
                    </td>
                    <td className="px-4 py-3.5 text-slate-700">
                      {doc.chunk_count}
                    </td>
                    <td className="px-4 py-3.5 text-slate-500">
                      {formatBytes(doc.file_size_bytes)}
                    </td>
                    <td className="px-4 py-3.5">
                      <span className="inline-flex items-center rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700 ring-1 ring-inset ring-emerald-200">
                        {doc.status}
                      </span>
                    </td>
                    <td className="px-6 py-3.5 text-right">
                      <button
                        type="button"
                        disabled={deletingId === doc.document_id}
                        onClick={() => handleDelete(doc)}
                        className="rounded-lg border border-red-200 bg-red-50 px-3 py-1.5 text-xs font-semibold text-red-700 transition hover:bg-red-100 disabled:opacity-50"
                      >
                        {deletingId === doc.document_id
                          ? "Removing..."
                          : "Remove"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

export default DocumentUpload;
