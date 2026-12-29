import React from "react";
import { formatDeadline, formatProviderType, formatStatusLabel } from "../utils.js";

export default function ScholarshipCard({
  scholarship,
  isSaved,
  onOpen,
  onSave,
}) {
  const ev = scholarship.evaluation;
  const status = ev?.status || "neutral";

  return (
    <article className="sch-card">
      <div className="sch-top">
        <div>
          <h3 className="sch-title">{scholarship.name}</h3>
          <div className="sch-provider">{scholarship.provider}</div>
        </div>
        <span className={`pill ${status}`}>
          {ev ? formatStatusLabel(ev.status) : "Unchecked"}
        </span>
      </div>

      <div className="sch-meta">
        <span>
          <strong>Amount:</strong> {scholarship.amount_text || "See circular"}
        </span>
        <span>
          <strong>Deadline:</strong>{" "}
          {formatDeadline(scholarship.last_date, scholarship.days_remaining)}
        </span>
        <span className="pill neutral">{formatProviderType(scholarship.provider_type)}</span>
        {ev && (
          <span className="pill info">{ev.match_score}% Match</span>
        )}
      </div>

      {ev && <p className="sch-reason">{ev.summary_reason}</p>}

      <div className="sch-actions">
        <button type="button" className="btn btn-primary btn-sm" onClick={() => onOpen(scholarship)}>
          View Details &amp; Reasons
        </button>
        <button
          type="button"
          className="btn btn-sm"
          disabled={isSaved}
          onClick={() => onSave(scholarship.id)}
        >
          {isSaved ? "✓ Tracked" : "+ Track"}
        </button>
      </div>
    </article>
  );
}
