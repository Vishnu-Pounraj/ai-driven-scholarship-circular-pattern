import React, { useState } from "react";
import { api } from "../api.js";

export default function NotificationsView({ notifications, onRefresh }) {
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");

  async function handleScan() {
    setBusy(true);
    setMsg("");
    try {
      const res = await api.scanDeadlines();
      setMsg(
        res.created > 0
          ? `Generated ${res.created} new deadline alert(s).`
          : "All upcoming deadline alerts are already up to date."
      );
      await onRefresh();
    } finally {
      setBusy(false);
    }
  }

  async function handleReadAll() {
    setBusy(true);
    try {
      await api.markAllNotificationsRead();
      await onRefresh();
    } finally {
      setBusy(false);
    }
  }

  async function handleMarkRead(id) {
    await api.markNotificationRead(id);
    await onRefresh();
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Deadline Notifications</h1>
          <p>Alerts for tracked and eligible scholarships closing within 30 days.</p>
        </div>
        <div className="row-gap">
          <button type="button" className="btn btn-primary" disabled={busy} onClick={handleScan}>
            Check Upcoming Deadlines
          </button>
          <button
            type="button"
            className="btn"
            disabled={busy || notifications.every((n) => n.is_read)}
            onClick={handleReadAll}
          >
            Mark All Read
          </button>
        </div>
      </div>

      {msg && <div className="alert info">{msg}</div>}

      {notifications.length === 0 ? (
        <div className="card empty-state">
          <h3>No notifications yet</h3>
          <p>Click “Check Upcoming Deadlines” to scan for eligible scholarships closing soon.</p>
        </div>
      ) : (
        <div>
          {notifications.map((n) => (
            <div key={n.id} className={`notif-item ${n.is_read ? "" : "unread"}`}>
              <div>
                <p className="notif-title">{n.title}</p>
                <p className="notif-msg">{n.message}</p>
              </div>
              {!n.is_read && (
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() => handleMarkRead(n.id)}
                >
                  Mark Read
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
