import React, { useState } from "react";

function SourceCard({ source }) {
  const [expanded, setExpanded] = useState(false);
  const scorePercent =
    typeof source.retrieval_score === "number"
      ? `${(source.retrieval_score * 100).toFixed(1)}%`
      : "N/A";

  return (
    <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 font-semibold text-slate-900">
          <span className="inline-flex h-5 w-5 items-center justify-center rounded bg-blue-100 text-[11px] font-bold text-blue-700">
            DOC
          </span>
          <span className="break-all">{source.document_name}</span>
        </div>
        <span
          className="inline-flex items-center rounded-full bg-blue-50 px-2 py-0.5 font-medium text-blue-700 ring-1 ring-inset ring-blue-200"
          title="Retrieval similarity score measures semantic closeness between your query and this policy passage, not factual certainty."
        >
          Retrieval Score: {scorePercent} ({source.retrieval_score?.toFixed(3)})
        </span>
      </div>

      <div className="mt-1.5 flex flex-wrap items-center gap-3 text-[11px] text-slate-500">
        {source.page_number !== null && source.page_number !== undefined && (
          <span>Page / Segment: {source.page_number}</span>
        )}
        {source.section && <span>Section: {source.section}</span>}
      </div>

      {source.excerpt && (
        <div className="mt-2">
          <button
            type="button"
            onClick={() => setExpanded((prev) => !prev)}
            className="text-[11px] font-medium text-blue-600 hover:text-blue-800"
          >
            {expanded ? "Hide policy excerpt" : "View retrieved policy excerpt"}
          </button>
          {expanded && (
            <p className="mt-1.5 whitespace-pre-line rounded border border-slate-200 bg-white p-2 text-[11px] leading-relaxed text-slate-600">
              {source.excerpt}
            </p>
          )}
        </div>
      )}
    </div>
  );
}

export default SourceCard;
