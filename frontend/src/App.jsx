import React, { useCallback, useEffect, useMemo, useState } from "react";
import { api, getToken, setToken } from "./api.js";
import AdminView from "./components/AdminView.jsx";
import ApplicationsView from "./components/ApplicationsView.jsx";
import AuthView from "./components/AuthView.jsx";
import NotificationsView from "./components/NotificationsView.jsx";
import ProfileView from "./components/ProfileView.jsx";
import ScholarshipCard from "./components/ScholarshipCard.jsx";
import ScholarshipModal from "./components/ScholarshipModal.jsx";
import UploadView from "./components/UploadView.jsx";

export default function App() {
  const [user, setUser] = useState(null);
  const [booting, setBooting] = useState(true);
  const [view, setView] = useState("dashboard");
  const [health, setHealth] = useState({ groq_configured: false });

  const [profile, setProfile] = useState(null);
  const [scholarships, setScholarships] = useState([]);
  const [applications, setApplications] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [selectedScholarship, setSelectedScholarship] = useState(null);
  const [globalError, setGlobalError] = useState("");

  // Explorer filters
  const [searchQ, setSearchQ] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [providerFilter, setProviderFilter] = useState("all");
  const [sortBy, setSortBy] = useState("match");

  const loadAll = useCallback(async () => {
    setGlobalError("");
    try {
      const [prof, schList, apps, notifs, hlth] = await Promise.all([
        api.getProfile(),
        api.listScholarships({ sort: "match" }),
        api.listApplications(),
        api.listNotifications(),
        api.health().catch(() => ({ groq_configured: false })),
      ]);
      setProfile(prof);
      setScholarships(schList);
      setApplications(apps);
      setNotifications(notifs);
      setHealth(hlth);
    } catch (err) {
      setGlobalError(err.message || "Could not load data from backend.");
    }
  }, []);

  useEffect(() => {
    async function boot() {
      const token = getToken();
      if (!token) {
        setBooting(false);
        return;
      }
      try {
        const me = await api.me();
        setUser(me);
        await loadAll();
      } catch {
        setToken(null);
      } finally {
        setBooting(false);
      }
    }
    boot();
  }, [loadAll]);

  async function handleAuthSuccess(loggedInUser) {
    setUser(loggedInUser);
    setView("dashboard");
    await loadAll();
  }

  function handleLogout() {
    setToken(null);
    setUser(null);
    setProfile(null);
    setScholarships([]);
    setApplications([]);
    setNotifications([]);
    setSelectedScholarship(null);
    setGlobalError("");
    setSearchQ("");
    setStatusFilter("all");
    setProviderFilter("all");
    setView("dashboard");
  }

  async function handleSaveApplication(scholarshipId) {
    try {
      await api.saveApplication({ scholarship_id: scholarshipId, status: "saved" });
      const apps = await api.listApplications();
      setApplications(apps);
    } catch (err) {
      setGlobalError(err.message);
    }
  }

  async function handleProfileUpdated(updatedProfile) {
    setProfile(updatedProfile);
    const schList = await api.listScholarships({ sort: "match" });
    setScholarships(schList);
    setSelectedScholarship((prev) =>
      prev ? schList.find((s) => s.id === prev.id) || prev : null
    );
  }

  const savedIds = useMemo(
    () => new Set(applications.map((a) => a.scholarship_id)),
    [applications]
  );

  const unreadCount = useMemo(
    () => notifications.filter((n) => !n.is_read).length,
    [notifications]
  );

  const stats = useMemo(() => {
    let eligible = 0;
    let partial = 0;
    let closingSoon = 0;
    for (const s of scholarships) {
      if (s.evaluation?.status === "eligible") eligible += 1;
      if (s.evaluation?.status === "partially_eligible") partial += 1;
      if (s.days_remaining !== null && s.days_remaining >= 0 && s.days_remaining <= 14) {
        closingSoon += 1;
      }
    }
    return { eligible, partial, closingSoon, total: scholarships.length };
  }, [scholarships]);

  const filteredScholarships = useMemo(() => {
    const q = searchQ.trim().toLowerCase();
    const list = scholarships.filter((s) => {
      if (q) {
        const hay = `${s.name} ${s.provider} ${s.description || ""}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      if (statusFilter !== "all" && s.evaluation?.status !== statusFilter) return false;
      if (providerFilter !== "all" && s.provider_type !== providerFilter) return false;
      return true;
    });

    const sorted = [...list];
    if (sortBy === "deadline") {
      sorted.sort((a, b) => (a.last_date || "2099-12-31").localeCompare(b.last_date || "2099-12-31"));
    } else if (sortBy === "amount") {
      sorted.sort((a, b) => (b.amount_max || b.amount_min || 0) - (a.amount_max || a.amount_min || 0));
    } else {
      const rank = { eligible: 0, partially_eligible: 1, not_eligible: 2 };
      sorted.sort((a, b) => {
        const ra = rank[a.evaluation?.status] ?? 3;
        const rb = rank[b.evaluation?.status] ?? 3;
        if (ra !== rb) return ra - rb;
        return (b.evaluation?.match_score ?? 0) - (a.evaluation?.match_score ?? 0);
      });
    }
    return sorted;
  }, [scholarships, searchQ, statusFilter, providerFilter, sortBy]);

  if (booting) {
    return (
      <div className="auth-wrapper">
        <div className="card">Loading ScholarPulse...</div>
      </div>
    );
  }

  if (!user) {
    return <AuthView onAuthSuccess={handleAuthSuccess} />;
  }

  return (
    <div className="app-shell">
      <header className="navbar">
        <div className="navbar-inner">
          <div className="brand">
            <span className="brand-mark">SP</span>
            <span>ScholarPulse</span>
          </div>

          <nav className="nav-links">
            <button
              type="button"
              className={`nav-btn ${view === "dashboard" ? "active" : ""}`}
              onClick={() => setView("dashboard")}
            >
              Dashboard
            </button>
            <button
              type="button"
              className={`nav-btn ${view === "explore" ? "active" : ""}`}
              onClick={() => setView("explore")}
            >
              Scholarships
            </button>
            <button
              type="button"
              className={`nav-btn ${view === "upload" ? "active" : ""}`}
              onClick={() => setView("upload")}
            >
              Parse Circular
            </button>
            <button
              type="button"
              className={`nav-btn ${view === "applications" ? "active" : ""}`}
              onClick={() => setView("applications")}
            >
              Tracker ({applications.length})
            </button>
            <button
              type="button"
              className={`nav-btn ${view === "profile" ? "active" : ""}`}
              onClick={() => setView("profile")}
            >
              Profile
            </button>
            <button
              type="button"
              className={`nav-btn ${view === "notifications" ? "active" : ""}`}
              onClick={() => setView("notifications")}
            >
              Alerts {unreadCount > 0 && <span className="badge-count">{unreadCount}</span>}
            </button>
            {user.role === "admin" && (
              <button
                type="button"
                className={`nav-btn ${view === "admin" ? "active" : ""}`}
                onClick={() => setView("admin")}
              >
                Admin
              </button>
            )}
          </nav>

          <div className="nav-user">
            <span className="nav-user-name">{user.full_name}</span>
            <button type="button" className="btn btn-sm" onClick={handleLogout}>
              Log Out
            </button>
          </div>
        </div>
      </header>

      <main className="container">
        {globalError && <div className="alert error">{globalError}</div>}

        {view === "dashboard" && (
          <div>
            <div className="page-header">
              <div>
                <h1>Welcome back, {user.full_name}</h1>
                <p>Your personalized scholarship eligibility summary and upcoming deadlines.</p>
              </div>
              <div className="row-gap">
                <button type="button" className="btn" onClick={() => setView("profile")}>
                  Edit Profile
                </button>
                <button type="button" className="btn btn-primary" onClick={() => setView("upload")}>
                  + Parse New Circular
                </button>
              </div>
            </div>

            {profile && profile.completeness < 100 && (
              <div className="alert info banner-row">
                <span>
                  Your profile is <strong>{profile.completeness}% complete</strong>. Add{" "}
                  {profile.missing_fields.slice(0, 3).join(", ")} to unlock more accurate matches.
                </span>
                <button type="button" className="btn btn-sm btn-primary" onClick={() => setView("profile")}>
                  Complete Profile
                </button>
              </div>
            )}

            <div className="stats-grid">
              <div className="stat-card">
                <div className="stat-label">Eligible</div>
                <div className="stat-value green">{stats.eligible}</div>
                <div className="stat-sub">Ready to apply now</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Partially Eligible</div>
                <div className="stat-value amber">{stats.partial}</div>
                <div className="stat-sub">Need review or extra profile info</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Closing in 14 Days</div>
                <div className="stat-value blue">{stats.closingSoon}</div>
                <div className="stat-sub">Out of {stats.total} active scholarships</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Tracked Applications</div>
                <div className="stat-value">{applications.length}</div>
                <div className="stat-sub">With document checklists</div>
              </div>
            </div>

            <div className="banner-row" style={{ marginBottom: 14 }}>
              <h2 style={{ margin: 0, fontSize: "1.2rem" }}>Top Scholarship Matches</h2>
              <button type="button" className="btn btn-sm" onClick={() => setView("explore")}>
                Explore All →
              </button>
            </div>

            {scholarships.length === 0 ? (
              <div className="card empty-state">
                <h3>No scholarships yet</h3>
                <p>Upload a scholarship circular PDF or paste text to extract your first scheme.</p>
              </div>
            ) : (
              <div className="scholarship-grid">
                {scholarships.slice(0, 6).map((sch) => (
                  <ScholarshipCard
                    key={sch.id}
                    scholarship={sch}
                    isSaved={savedIds.has(sch.id)}
                    onOpen={setSelectedScholarship}
                    onSave={handleSaveApplication}
                  />
                ))}
              </div>
            )}
          </div>
        )}

        {view === "explore" && (
          <div>
            <div className="page-header">
              <div>
                <h1>Scholarship Explorer</h1>
                <p>Filter extracted scholarships by eligibility result, provider type, and deadline.</p>
              </div>
            </div>

            <div className="filters-bar">
              <input
                type="search"
                placeholder="Search by scholarship name or provider..."
                value={searchQ}
                onChange={(e) => setSearchQ(e.target.value)}
              />
              <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
                <option value="all">All Statuses</option>
                <option value="eligible">Eligible</option>
                <option value="partially_eligible">Partially Eligible</option>
                <option value="not_eligible">Not Eligible</option>
              </select>
              <select value={providerFilter} onChange={(e) => setProviderFilter(e.target.value)}>
                <option value="all">All Providers</option>
                <option value="govt_central">Central Govt</option>
                <option value="govt_state">State Govt</option>
                <option value="private">Private</option>
                <option value="ngo">NGO</option>
              </select>
              <select value={sortBy} onChange={(e) => setSortBy(e.target.value)}>
                <option value="match">Sort: Best Match</option>
                <option value="deadline">Sort: Soonest Deadline</option>
                <option value="amount">Sort: Highest Amount</option>
              </select>
            </div>

            {filteredScholarships.length === 0 ? (
              <div className="card empty-state">
                <p>No scholarships match the selected filters.</p>
              </div>
            ) : (
              <div className="scholarship-grid">
                {filteredScholarships.map((sch) => (
                  <ScholarshipCard
                    key={sch.id}
                    scholarship={sch}
                    isSaved={savedIds.has(sch.id)}
                    onOpen={setSelectedScholarship}
                    onSave={handleSaveApplication}
                  />
                ))}
              </div>
            )}
          </div>
        )}

        {view === "upload" && (
          <UploadView
            groqConfigured={Boolean(health.groq_configured)}
            onParsed={loadAll}
            onOpenScholarship={setSelectedScholarship}
          />
        )}

        {view === "applications" && (
          <ApplicationsView
            applications={applications}
            onRefresh={loadAll}
            onOpenScholarship={setSelectedScholarship}
          />
        )}

        {view === "profile" && (
          <ProfileView profile={profile} onProfileUpdated={handleProfileUpdated} />
        )}

        {view === "notifications" && (
          <NotificationsView notifications={notifications} onRefresh={loadAll} />
        )}

        {view === "admin" && user.role === "admin" && (
          <AdminView onScholarshipsChanged={loadAll} />
        )}
      </main>

      {selectedScholarship && (
        <ScholarshipModal
          scholarship={selectedScholarship}
          isSaved={savedIds.has(selectedScholarship.id)}
          onClose={() => setSelectedScholarship(null)}
          onSave={handleSaveApplication}
        />
      )}
    </div>
  );
}
