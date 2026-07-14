import { useState } from "react";
import { searchJobs } from "../services/api.js";

const EXPERIENCE_OPTIONS = [
  { value: "", label: "Any level" },
  { value: "internship", label: "Internship" },
  { value: "entry", label: "Entry-level" },
  { value: "mid", label: "Mid-level" },
  { value: "senior", label: "Senior" },
];

function scoreColor(score) {
  if (score === null || score === undefined) return "var(--ink-faint)";
  if (score >= 60) return "var(--pass)";
  if (score >= 30) return "var(--gold-hover)";
  return "var(--flag)";
}

function JobCard({ job }) {
  return (
    <div
      style={{
        border: "1px solid var(--line)",
        borderRadius: "var(--radius)",
        background: "var(--panel-raised)",
        padding: "14px 16px",
        marginBottom: "10px",
        display: "flex",
        justifyContent: "space-between",
        gap: "16px",
        alignItems: "center",
      }}
    >
      <div style={{ minWidth: 0 }}>
        <div style={{ fontFamily: "var(--font-display)", fontWeight: 600, fontSize: "15px" }}>
          {job.title}
        </div>
        <div style={{ fontSize: "13px", color: "var(--ink-soft)", marginTop: "2px" }}>
          {job.company}
          {job.location ? ` — ${job.location}` : ""}
        </div>
        {(job.salary_min || job.salary_max) && (
          <div style={{ fontSize: "12px", color: "var(--ink-faint)", marginTop: "4px" }}>
            {job.salary_min ? `₹${Math.round(job.salary_min).toLocaleString("en-IN")}` : ""}
            {job.salary_min && job.salary_max ? " – " : ""}
            {job.salary_max ? `₹${Math.round(job.salary_max).toLocaleString("en-IN")}` : ""}
          </div>
        )}
      </div>
      <div style={{ display: "flex", alignItems: "center", gap: "14px", flexShrink: 0 }}>
        {job.match_score !== null && job.match_score !== undefined && (
          <div style={{ textAlign: "center" }}>
            <div
              style={{
                fontFamily: "var(--font-mono)",
                fontWeight: 600,
                fontSize: "16px",
                color: scoreColor(job.match_score),
              }}
            >
              {job.match_score}%
            </div>
            <div
              style={{
                fontFamily: "var(--font-mono)",
                fontSize: "9px",
                letterSpacing: "0.05em",
                textTransform: "uppercase",
                color: "var(--ink-faint)",
              }}
            >
              match
            </div>
          </div>
        )}
        <a
          href={job.apply_link}
          target="_blank"
          rel="noopener noreferrer"
          className="download-btn"
          style={{ textDecoration: "none", display: "inline-block" }}
        >
          Apply
        </a>
      </div>
    </div>
  );
}

export default function JobSearchTab({ resumeText, jobDescriptionText }) {
  const [location, setLocation] = useState("");
  const [experience, setExperience] = useState("");
  const [status, setStatus] = useState("idle"); // idle | loading | success | error
  const [jobs, setJobs] = useState([]);
  const [queryUsed, setQueryUsed] = useState("");
  const [errorMessage, setErrorMessage] = useState("");

  const handleSearch = async () => {
    setStatus("loading");
    setErrorMessage("");
    try {
      const data = await searchJobs(resumeText, jobDescriptionText, location, experience);
      setJobs(data.jobs || []);
      setQueryUsed(data.query_used || "");
      setStatus("success");
    } catch (err) {
      setErrorMessage(err.message || "Job search failed.");
      setStatus("error");
    }
  };

  return (
    <div>
      <div
        style={{
          display: "flex",
          gap: "10px",
          flexWrap: "wrap",
          marginBottom: "18px",
          alignItems: "flex-end",
        }}
      >
        <div style={{ flex: "1 1 180px" }}>
          <div className="field-label">
            <span>Location</span>
          </div>
          <input
            type="text"
            value={location}
            onChange={(e) => setLocation(e.target.value)}
            placeholder="e.g. Bangalore, Remote"
            style={{
              width: "100%",
              padding: "9px 10px",
              border: "1px solid var(--line-strong)",
              borderRadius: "var(--radius)",
              fontFamily: "var(--font-body)",
              fontSize: "13.5px",
              background: "var(--panel-raised)",
              color: "var(--ink)",
            }}
          />
        </div>
        <div style={{ flex: "1 1 160px" }}>
          <div className="field-label">
            <span>Experience</span>
          </div>
          <select
            value={experience}
            onChange={(e) => setExperience(e.target.value)}
            style={{
              width: "100%",
              padding: "9px 10px",
              border: "1px solid var(--line-strong)",
              borderRadius: "var(--radius)",
              fontFamily: "var(--font-body)",
              fontSize: "13.5px",
              background: "var(--panel-raised)",
              color: "var(--ink)",
            }}
          >
            {EXPERIENCE_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>
        <button
          type="button"
          className="submit-btn"
          style={{ width: "auto", padding: "10px 22px" }}
          onClick={handleSearch}
          disabled={status === "loading"}
        >
          {status === "loading" ? "Searching..." : "Search Jobs"}
        </button>
      </div>

      {status === "error" && <div className="error-banner">{errorMessage}</div>}

      {status === "loading" && (
        <div className="loading-block">
          <div className="spinner" aria-hidden="true" />
          <span className="loading-label">Querying job listings...</span>
        </div>
      )}

      {status === "success" && (
        <>
          <div
            style={{
              fontFamily: "var(--font-mono)",
              fontSize: "11.5px",
              color: "var(--ink-faint)",
              marginBottom: "12px",
            }}
          >
            {jobs.length} results for &quot;{queryUsed}&quot;, sorted by relevance
          </div>
          {jobs.length === 0 && (
            <div className="empty-state">
              <h3>No listings found</h3>
              <p>Try a broader location or a different experience level.</p>
            </div>
          )}
          {jobs.map((job, i) => (
            <JobCard key={`${job.apply_link}-${i}`} job={job} />
          ))}
        </>
      )}

      {status === "idle" && (
        <div className="empty-state">
          <h3>Search for matching roles</h3>
          <p>
            Uses your generated resume and the target job description to find
            and rank real listings. Filter by location or experience level
            above.
          </p>
        </div>
      )}
    </div>
  );
}
