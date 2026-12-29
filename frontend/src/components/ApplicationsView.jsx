import React, { useState } from "react";
import { api } from "../api.js";
import { formatDeadline, formatStatusLabel } from "../utils.js";

export default function ApplicationsView({ applications, onRefresh, onOpenScholarship }) {
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState("");

  async function handleStatusChange(appId, status) {
    setBusyId(appId);
    setError("");
    try {
      await api.updateApplication(appId, { status });
      await onRefresh();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  }

  async function handleToggleDoc(appId, docId, isReady) {
    setBusyId(appId);
    setError("");
    try {
      await api.toggleChecklist(appId, docId, isReady);
      await onRefresh();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  }

  async function handleRemove(appId) {
    setBusyId(appId);
    setError("");
    try {
      await api.deleteApplication(appId);
      await onRefresh();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>My Applications &amp; Document Checklist</h1>
          <p>Track saved scholarships, monitor deadlines, and check off required documents.</p>
        </div>
      </div>

      {error && <div className="alert error">{error}</div>}

      {applications.length === 0 ? (
        <div className="card empty-state">
          <h3>No tracked scholarships yet</h3>
          <p>Browse scholarships and click “+ Track” to create a personal checklist and deadline reminder.</p>
        </div>
      ) : (
        <div className="stack-sm">
          {applications.map((app) => {
            const sch = app.scholarship;
            return (
              <div key={app.id} className="card">
                <div className="banner-row" style={{ marginBottom: 12 }}>
                  <div>
                    <h3 style={{ margin: "0 0 4px" }}>{sch.name}</h3>
                    <div className="muted">
                      {sch.provider} • Deadline:{" "}
                      {formatDeadline(sch.last_date, sch.days_remaining)}
                    </div>
                  </div>

                  <div className="row-gap">
                    {sch.evaluation && (
                      <span className={`pill ${sch.evaluation.status}`}>
                        {formatStatusLabel(sch.evaluation.status)}
                      </span>
                    )}
                    <select
                      value={app.status}
                      disabled={busyId === app.id}
                      onChange={(e) => handleStatusChange(app.id, e.target.value)}
                      style={{
                        padding: "6px 10px",
                        borderRadius: 8,
                        border: "1px solid var(--border)",
                        fontSize: "0.85rem",
                      }}
                    >
                      <option value="saved">Saved</option>
                      <option value="in_progress">In Progress</option>
                      <option value="submitted">Submitted</option>
                      <option value="awarded">Awarded</option>
                    </select>
                    <button
                      type="button"
                      className="btn btn-sm"
                      onClick={() => onOpenScholarship(sch)}
                    >
                      Details
                    </button>
                    <button
                      type="button"
                      className="btn btn-danger btn-sm"
                      disabled={busyId === app.id}
                      onClick={() => handleRemove(app.id)}
                    >
                      Remove
                    </button>
                  </div>
                </div>

                <div style={{ marginBottom: 12 }}>
                  <div className="banner-row" style={{ marginBottom: 5 }}>
                    <span className="muted">
                      Document Readiness:{" "}
                      <strong>
                        {app.ready_count}/{app.total_docs} ready ({app.readiness_percentage}%)
                      </strong>
                    </span>
                  </div>
                  <div className="progress-track">
                    <div
                      className={`progress-fill ${app.readiness_percentage === 100 ? "green" : ""}`}
                      style={{ width: `${app.readiness_percentage}%` }}
                    />
                  </div>
                </div>

                {app.checklist.length > 0 ? (
                  <div className="form-grid">
                    {app.checklist.map((item) => (
                      <label
                        key={item.document_id}
                        className={`checklist-item ${item.is_ready ? "ready" : ""}`}
                        style={{ cursor: "pointer", marginBottom: 0 }}
                      >
                        <input
                          type="checkbox"
                          checked={item.is_ready}
                          disabled={busyId === app.id}
                          onChange={(e) =>
                            handleToggleDoc(app.id, item.document_id, e.target.checked)
                          }
                        />
                        <div>
                          <div style={{ fontWeight: 600, fontSize: "0.88rem" }}>
                            {item.doc_name}
                          </div>
                          <div className="checklist-meta">
                            {item.is_mandatory ? "Mandatory" : "Optional"}
                            {item.notes ? ` • ${item.notes}` : ""}
                          </div>
                        </div>
                      </label>
                    ))}
                  </div>
                ) : (
                  <p className="muted" style={{ margin: 0 }}>
                    No documents extracted for this scholarship.
                  </p>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
