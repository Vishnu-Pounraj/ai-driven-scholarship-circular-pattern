import React from "react";
import {
  formatCriterionValue,
  formatDeadline,
  formatOutcomeLabel,
  formatProviderType,
  formatStatusLabel,
  outcomeClass,
} from "../utils.js";

export default function ScholarshipModal({
  scholarship,
  isSaved,
  onClose,
  onSave,
}) {
  if (!scholarship) return null;
  const ev = scholarship.evaluation;

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-panel" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <h2>{scholarship.name}</h2>
            <div className="muted">
              {scholarship.provider} • {formatProviderType(scholarship.provider_type)} • Confidence{" "}
              {Math.round((scholarship.extraction_confidence || 0.8) * 100)}%
            </div>
          </div>
          <button type="button" className="btn btn-sm" onClick={onClose}>
            ✕ Close
          </button>
        </div>

        <div className="row-gap" style={{ marginBottom: 14 }}>
          {ev && (
            <span className={`pill ${ev.status}`}>
              {formatStatusLabel(ev.status)} ({ev.match_score}%)
            </span>
          )}
          <span className="pill info">{scholarship.amount_text || "Amount not specified"}</span>
          <span className="pill neutral">
            Deadline: {formatDeadline(scholarship.last_date, scholarship.days_remaining)}
          </span>
          {scholarship.verification_status === "needs_review" && (
            <span className="pill needs_review">Needs Review</span>
          )}
        </div>

        {scholarship.description && (
          <p style={{ marginTop: 0, fontSize: "0.94rem" }}>{scholarship.description}</p>
        )}

        {ev && (
          <div
            className={`alert ${
              ev.status === "eligible"
                ? "success"
                : ev.status === "not_eligible"
                ? "error"
                : "info"
            }`}
          >
            <strong>Eligibility Summary:</strong> {ev.summary_reason}
          </div>
        )}

        <h3 className="section-title">Eligibility Criteria Breakdown</h3>
        {ev && ev.criteria && ev.criteria.length > 0 ? (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Status</th>
                  <th>Criterion</th>
                  <th>Your Value</th>
                  <th>Explanation &amp; Circular Quote</th>
                </tr>
              </thead>
              <tbody>
                {ev.criteria.map((c, idx) => (
                  <tr key={c.rule_id || idx}>
                    <td>
                      <span className={`pill ${outcomeClass(c.outcome)}`}>
                        {formatOutcomeLabel(c.outcome)}
                      </span>
                    </td>
                    <td>
                      <strong>{c.description}</strong>
                      <div className="muted">
                        {c.is_soft_preference
                          ? "Preference"
                          : c.is_mandatory
                          ? "Mandatory"
                          : "Optional"}
                        {c.source_page ? ` • p.${c.source_page}` : ""}
                      </div>
                    </td>
                    <td>{formatCriterionValue(c.field, c.student_value)}</td>
                    <td>
                      <div>{c.reason}</div>
                      {c.raw_quote && (
                        <span className="quote-text">“{c.raw_quote}”</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="muted">No structured rules extracted yet.</p>
        )}

        <h3 className="section-title">Required Documents</h3>
        {scholarship.documents && scholarship.documents.length > 0 ? (
          <ul className="steps-list">
            {scholarship.documents.map((doc) => (
              <li key={doc.id}>
                <strong>{doc.doc_name}</strong>{" "}
                <span className="muted">
                  ({doc.is_mandatory ? "Mandatory" : "Optional"})
                  {doc.notes ? ` — ${doc.notes}` : ""}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="muted">No document checklist extracted.</p>
        )}

        {scholarship.application_steps && scholarship.application_steps.length > 0 && (
          <>
            <h3 className="section-title">Application Guidance</h3>
            <ol className="steps-list">
              {scholarship.application_steps.map((step, i) => (
                <li key={i}>{step}</li>
              ))}
            </ol>
          </>
        )}

        <div className="row-gap" style={{ marginTop: 22, justifyContent: "space-between" }}>
          <div className="row-gap">
            <button
              type="button"
              className="btn btn-primary"
              disabled={isSaved}
              onClick={() => onSave(scholarship.id)}
            >
              {isSaved ? "✓ Added to My Applications" : "+ Track & Open Checklist"}
            </button>
            {scholarship.apply_url && (
              <a
                className="btn"
                href={scholarship.apply_url}
                target="_blank"
                rel="noreferrer"
              >
                Official Portal ↗
              </a>
            )}
          </div>
          <button type="button" className="btn" onClick={onClose}>
            Done
          </button>
        </div>
      </div>
    </div>
  );
}
