import React, { useState } from "react";
import { api } from "../api.js";
import { formatStatusLabel } from "../utils.js";

export default function UploadView({ groqConfigured, onParsed, onOpenScholarship }) {
  const [tab, setTab] = useState("pdf");
  const [file, setFile] = useState(null);
  const [url, setUrl] = useState("");
  const [urlTitle, setUrlTitle] = useState("");
  const [textTitle, setTextTitle] = useState("");
  const [rawText, setRawText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  async function handlePdfSubmit(e) {
    e.preventDefault();
    if (!file) {
      setError("Please select a PDF file first.");
      return;
    }
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const data = await api.uploadCircularPdf(file);
      setResult(data);
      onParsed();
    } catch (err) {
      setError(err.message || "Failed to parse PDF circular.");
    } finally {
      setLoading(false);
    }
  }

  async function handleUrlSubmit(e) {
    e.preventDefault();
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const data = await api.parseCircularUrl({ url, title: urlTitle || undefined });
      setResult(data);
      onParsed();
    } catch (err) {
      setError(err.message || "Failed to fetch and parse URL.");
    } finally {
      setLoading(false);
    }
  }

  async function handleTextSubmit(e) {
    e.preventDefault();
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const data = await api.parseCircularText({ title: textTitle, text: rawText });
      setResult(data);
      onParsed();
    } catch (err) {
      setError(err.message || "Failed to parse circular text.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Parse Scholarship Circular</h1>
          <p>Upload a PDF circular, fetch a notification URL, or paste raw text for instant rule extraction.</p>
        </div>
        <span className={`pill ${groqConfigured ? "eligible" : "partially_eligible"}`}>
          {groqConfigured ? "Groq AI Active" : "Fallback NLP Mode (set GROQ_API_KEY)"}
        </span>
      </div>

      <div className="card">
        <div className="tabs">
          <button type="button" className={`tab-btn ${tab === "pdf" ? "active" : ""}`} onClick={() => setTab("pdf")}>
            Upload PDF
          </button>
          <button type="button" className={`tab-btn ${tab === "url" ? "active" : ""}`} onClick={() => setTab("url")}>
            Fetch from URL
          </button>
          <button type="button" className={`tab-btn ${tab === "text" ? "active" : ""}`} onClick={() => setTab("text")}>
            Paste Circular Text
          </button>
        </div>

        {error && <div className="alert error">{error}</div>}

        {tab === "pdf" && (
          <form onSubmit={handlePdfSubmit}>
            <div className="dropzone">
              <strong>Choose a text-based scholarship circular PDF</strong>
              <p className="muted">Max size 10 MB • Duplicate files are automatically reused</p>
              <input
                type="file"
                accept="application/pdf,.pdf"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
              />
              {file && <p className="muted">Selected: {file.name}</p>}
            </div>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? "Parsing PDF & Extracting Rules..." : "Parse PDF Circular"}
            </button>
          </form>
        )}

        {tab === "url" && (
          <form onSubmit={handleUrlSubmit}>
            <div className="field">
              <label htmlFor="circUrl">Official Circular / Webpage URL</label>
              <input
                id="circUrl"
                type="url"
                placeholder="https://example.gov.in/scholarship-notification-2027"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="urlTitle">Title Hint (optional)</label>
              <input
                id="urlTitle"
                type="text"
                placeholder="e.g., Merit Scholarship 2027"
                value={urlTitle}
                onChange={(e) => setUrlTitle(e.target.value)}
              />
            </div>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? "Fetching & Extracting..." : "Fetch & Parse URL"}
            </button>
          </form>
        )}

        {tab === "text" && (
          <form onSubmit={handleTextSubmit}>
            <div className="field">
              <label htmlFor="textTitle">Circular Title</label>
              <input
                id="textTitle"
                type="text"
                placeholder="e.g., State Engineering Merit Scholarship 2027"
                value={textTitle}
                onChange={(e) => setTextTitle(e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="rawText">Notification Text</label>
              <textarea
                id="rawText"
                rows={8}
                placeholder="Paste scholarship circular details including eligibility criteria, income limits, amount, required documents, and last date..."
                value={rawText}
                onChange={(e) => setRawText(e.target.value)}
                required
              />
            </div>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? "Extracting Rules..." : "Extract Scholarship Details"}
            </button>
          </form>
        )}
      </div>

      {result && (
        <div className="card" style={{ marginTop: 18 }}>
          <div className="banner-row" style={{ marginBottom: 12 }}>
            <div>
              <h2 style={{ margin: 0, fontSize: "1.15rem" }}>Extraction Complete: {result.title}</h2>
              <div className="muted">
                Method: <strong>{result.extraction_method}</strong> • Pages: {result.page_count} • Status:{" "}
                {formatStatusLabel(result.status)}
              </div>
            </div>
          </div>

          <div className="stack-sm">
            {result.scholarships.map((sch) => (
              <div key={sch.id} className="notif-item" style={{ marginBottom: 0 }}>
                <div>
                  <p className="notif-title">{sch.name}</p>
                  <p className="notif-msg">
                    {sch.provider} • {sch.amount_text || "Amount N/A"} • Deadline:{" "}
                    {sch.last_date || "Not found"} • {sch.rules.length} rule(s),{" "}
                    {sch.documents.length} document(s)
                  </p>
                  {sch.evaluation && (
                    <div className="row-gap" style={{ marginTop: 8 }}>
                      <span className={`pill ${sch.evaluation.status}`}>
                        {formatStatusLabel(sch.evaluation.status)} ({sch.evaluation.match_score}%)
                      </span>
                      <span className="muted">{sch.evaluation.summary_reason}</span>
                    </div>
                  )}
                </div>
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  onClick={() => onOpenScholarship(sch)}
                >
                  Inspect Rules
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
