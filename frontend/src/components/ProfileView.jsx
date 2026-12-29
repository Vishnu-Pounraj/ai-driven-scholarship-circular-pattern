import React, { useEffect, useState } from "react";
import { api } from "../api.js";

const EMPTY_FORM = {
  dob: "",
  gender: "",
  category: "",
  state: "",
  annual_family_income: "",
  education_level: "",
  course: "",
  year_of_study: "",
  institution_type: "",
  marks_percentage: "",
  disability_status: false,
  hosteller: false,
  is_first_gen: false,
};

export default function ProfileView({ profile, onProfileUpdated }) {
  const [form, setForm] = useState(EMPTY_FORM);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (profile) {
      setForm({
        dob: profile.dob || "",
        gender: profile.gender || "",
        category: profile.category || "",
        state: profile.state || "",
        annual_family_income:
          profile.annual_family_income !== null && profile.annual_family_income !== undefined
            ? String(profile.annual_family_income)
            : "",
        education_level: profile.education_level || "",
        course: profile.course || "",
        year_of_study:
          profile.year_of_study !== null && profile.year_of_study !== undefined
            ? String(profile.year_of_study)
            : "",
        institution_type: profile.institution_type || "",
        marks_percentage:
          profile.marks_percentage !== null && profile.marks_percentage !== undefined
            ? String(profile.marks_percentage)
            : "",
        disability_status: Boolean(profile.disability_status),
        hosteller: Boolean(profile.hosteller),
        is_first_gen: Boolean(profile.is_first_gen),
      });
    }
  }, [profile]);

  function update(key, value) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    setMessage("");
    setError("");
    try {
      const payload = {
        dob: form.dob || null,
        gender: form.gender || null,
        category: form.category || null,
        state: form.state || null,
        annual_family_income: form.annual_family_income ? Number(form.annual_family_income) : null,
        education_level: form.education_level || null,
        course: form.course || null,
        year_of_study: form.year_of_study ? Number(form.year_of_study) : null,
        institution_type: form.institution_type || null,
        marks_percentage: form.marks_percentage ? Number(form.marks_percentage) : null,
        disability_status: form.disability_status,
        hosteller: form.hosteller,
        is_first_gen: form.is_first_gen,
      };
      const updated = await api.updateProfile(payload);
      onProfileUpdated(updated);
      setMessage("Profile saved! Eligibility matches have been recalculated.");
    } catch (err) {
      setError(err.message || "Could not save profile.");
    } finally {
      setSaving(false);
    }
  }

  const pct = profile?.completeness ?? 0;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Student Profile</h1>
          <p>Keep your academic, personal, and income details updated for accurate matching.</p>
        </div>
        <div style={{ minWidth: 220 }}>
          <div className="muted" style={{ marginBottom: 5 }}>
            Profile Completeness: <strong>{pct}%</strong>
          </div>
          <div className="progress-track">
            <div className={`progress-fill ${pct === 100 ? "green" : ""}`} style={{ width: `${pct}%` }} />
          </div>
        </div>
      </div>

      <div className="card">
        {message && <div className="alert success">{message}</div>}
        {error && <div className="alert error">{error}</div>}
        {profile?.missing_fields?.length > 0 && (
          <div className="alert info">
            Missing fields affecting eligibility checks: {profile.missing_fields.join(", ")}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="form-grid">
            <div className="field">
              <label htmlFor="dob">Date of Birth</label>
              <input id="dob" type="date" value={form.dob} onChange={(e) => update("dob", e.target.value)} />
            </div>

            <div className="field">
              <label htmlFor="gender">Gender</label>
              <select id="gender" value={form.gender} onChange={(e) => update("gender", e.target.value)}>
                <option value="">Select gender</option>
                <option value="Female">Female</option>
                <option value="Male">Male</option>
                <option value="Other">Other</option>
              </select>
            </div>

            <div className="field">
              <label htmlFor="category">Category</label>
              <select id="category" value={form.category} onChange={(e) => update("category", e.target.value)}>
                <option value="">Select category</option>
                <option value="General">General</option>
                <option value="OBC">OBC</option>
                <option value="SC">SC</option>
                <option value="ST">ST</option>
                <option value="EWS">EWS</option>
                <option value="Minority">Minority</option>
              </select>
            </div>

            <div className="field">
              <label htmlFor="state">State / Domicile</label>
              <input
                id="state"
                type="text"
                placeholder="e.g., Karnataka"
                value={form.state}
                onChange={(e) => update("state", e.target.value)}
              />
            </div>

            <div className="field">
              <label htmlFor="income">Annual Family Income (₹)</label>
              <input
                id="income"
                type="number"
                min="0"
                step="1000"
                placeholder="e.g., 210000"
                value={form.annual_family_income}
                onChange={(e) => update("annual_family_income", e.target.value)}
              />
            </div>

            <div className="field">
              <label htmlFor="education_level">Education Level</label>
              <select
                id="education_level"
                value={form.education_level}
                onChange={(e) => update("education_level", e.target.value)}
              >
                <option value="">Select level</option>
                <option value="School">School (10th / 12th)</option>
                <option value="Diploma">Diploma</option>
                <option value="UG">Undergraduate (UG)</option>
                <option value="PG">Postgraduate (PG)</option>
                <option value="PhD">PhD</option>
              </select>
            </div>

            <div className="field">
              <label htmlFor="course">Course / Branch</label>
              <input
                id="course"
                type="text"
                placeholder="e.g., B.Tech Computer Science"
                value={form.course}
                onChange={(e) => update("course", e.target.value)}
              />
            </div>

            <div className="field">
              <label htmlFor="year_of_study">Year of Study</label>
              <input
                id="year_of_study"
                type="number"
                min="1"
                max="10"
                placeholder="e.g., 2"
                value={form.year_of_study}
                onChange={(e) => update("year_of_study", e.target.value)}
              />
            </div>

            <div className="field">
              <label htmlFor="institution_type">Institution Type</label>
              <select
                id="institution_type"
                value={form.institution_type}
                onChange={(e) => update("institution_type", e.target.value)}
              >
                <option value="">Select type</option>
                <option value="govt">Government / Aided</option>
                <option value="private">Private</option>
              </select>
            </div>

            <div className="field">
              <label htmlFor="marks">Previous Qualifying Marks (%)</label>
              <input
                id="marks"
                type="number"
                min="0"
                max="100"
                step="0.1"
                placeholder="e.g., 78.5"
                value={form.marks_percentage}
                onChange={(e) => update("marks_percentage", e.target.value)}
              />
            </div>
          </div>

          <div className="row-gap" style={{ margin: "12px 0 20px" }}>
            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={form.disability_status}
                onChange={(e) => update("disability_status", e.target.checked)}
              />
              Person with Disability (PwD)
            </label>
            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={form.hosteller}
                onChange={(e) => update("hosteller", e.target.checked)}
              />
              Staying in Hostel / PG
            </label>
            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={form.is_first_gen}
                onChange={(e) => update("is_first_gen", e.target.checked)}
              />
              First-generation college learner
            </label>
          </div>

          <button type="submit" className="btn btn-primary" disabled={saving}>
            {saving ? "Saving & Recalculating..." : "Save Profile & Match Scholarships"}
          </button>
        </form>
      </div>
    </div>
  );
}
