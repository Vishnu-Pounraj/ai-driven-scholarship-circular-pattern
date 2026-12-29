import React, { useEffect, useState } from "react";
import { api } from "../api.js";
import { formatStatusLabel } from "../utils.js";

export default function AdminView({ onScholarshipsChanged }) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadQueue() {
    setLoading(true);
    setError("");
    try {
      const data = await api.adminReviewQueue();
      setItems(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadQueue();
  }, []);

  async function handlePublish(id) {
    setError("");
    try {
      await api.adminUpdateScholarship(id, { verification_status: "published" });
      await loadQueue();
      onScholarshipsChanged();
    } catch (err) {
      setError(err.message || "Could not approve scholarship.");
    }
  }

  async function handleDelete(id) {
    setError("");
    try {
      await api.adminDeleteScholarship(id);
      await loadQueue();
      onScholarshipsChanged();
    } catch (err) {
      setError(err.message || "Could not delete scholarship.");
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Admin Review Console</h1>
          <p>Verify AI-extracted scholarships, approve flagged circulars, or remove outdated items.</p>
        </div>
      </div>

      {error && <div className="alert error">{error}</div>}

      <div className="card">
        {loading ? (
          <p className="muted">Loading review queue...</p>
        ) : items.length === 0 ? (
          <p className="muted">No scholarships found.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Scholarship</th>
                  <th>Amount</th>
                  <th>Last Date</th>
                  <th>Confidence</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {items.map((sch) => (
                  <tr key={sch.id}>
                    <td>
                      <strong>{sch.name}</strong>
                      <div className="muted">{sch.provider}</div>
                    </td>
                    <td>{sch.amount_text || "—"}</td>
                    <td>{sch.last_date || "—"}</td>
                    <td>{Math.round((sch.extraction_confidence || 0.8) * 100)}%</td>
                    <td>
                      <span className={`pill ${sch.verification_status === "published" ? "eligible" : "needs_review"}`}>
                        {formatStatusLabel(sch.verification_status)}
                      </span>
                    </td>
                    <td>
                      <div className="row-gap">
                        {sch.verification_status !== "published" && (
                          <button
                            type="button"
                            className="btn btn-primary btn-sm"
                            onClick={() => handlePublish(sch.id)}
                          >
                            Approve
                          </button>
                        )}
                        <button
                          type="button"
                          className="btn btn-danger btn-sm"
                          onClick={() => handleDelete(sch.id)}
                        >
                          Delete
                        </button>
                      </div>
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
