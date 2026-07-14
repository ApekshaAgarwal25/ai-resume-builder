import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import ScoreGauge from "./ScoreGauge.jsx";
import JobSearchTab from "./JobSearchTab.jsx";
import { exportDocument } from "../services/api.js";

const TABS = [
  { key: "resume", label: "Resume", filename: "resume.md", exportTitle: "Resume", exportable: true },
  { key: "ats_report", label: "ATS Report", filename: "ats_report.md", exportable: false },
  { key: "improvement_plan", label: "Improvement Plan", filename: "improvement_plan.md", exportable: false },
  { key: "cover_letter", label: "Cover Letter", filename: "cover_letter.md", exportTitle: "Cover Letter", exportable: true },
  { key: "interview_questions", label: "Interview Prep", filename: "interview_questions.md", exportable: false },
  { key: "job_search", label: "Job Search", filename: null, exportable: false },
];

function downloadMarkdown(filename, content) {
  const blob = new Blob([content], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

function verdictFor(score) {
  if (score >= 75) return { text: "Likely to pass ATS screening", tone: "pass" };
  if (score >= 50) return { text: "Borderline — worth revising", tone: "warn" };
  return { text: "Needs significant revision", tone: "flag" };
}

export default function ResultsTabs({ results, jobDescriptionText }) {
  const [activeTab, setActiveTab] = useState("resume");
  const [exporting, setExporting] = useState(null); // "pdf" | "docx" | null
  const active = TABS.find((t) => t.key === activeTab);
  const content = results[active.key] || "";
  const { ats_score: score } = results;

  const handleExport = async (format) => {
    setExporting(format);
    try {
      const blob = await exportDocument(content, active.exportTitle, format);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${active.exportTitle}.${format}`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err) {
      alert(err.message || "Export failed.");
    } finally {
      setExporting(null);
    }
  };

  return (
    <div className="panel">
      {typeof score === "number" && (
        <div className="scorecard">
          <ScoreGauge score={score} />
          <div className="gauge-readout">
            <span className="eyebrow">ATS Compliance Score</span>
            <div className={`verdict ${verdictFor(score).tone}`}>
              {verdictFor(score).text}
            </div>
          </div>
        </div>
      )}

      <div className="tab-row" role="tablist">
        {TABS.map((tab) => (
          <button
            key={tab.key}
            role="tab"
            type="button"
            aria-selected={activeTab === tab.key}
            className={`tab-btn ${activeTab === tab.key ? "active" : ""}`}
            onClick={() => setActiveTab(tab.key)}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <div className="tab-panel">
        {active.key === "job_search" ? (
          <JobSearchTab resumeText={results.resume} jobDescriptionText={jobDescriptionText} />
        ) : (
          <>
            <div className="tab-panel-toolbar">
              {active.exportable && (
                <>
                  <button
                    type="button"
                    className="download-btn"
                    onClick={() => handleExport("pdf")}
                    disabled={exporting !== null}
                    style={{ marginRight: "8px" }}
                  >
                    {exporting === "pdf" ? "Exporting..." : "Download PDF"}
                  </button>
                  <button
                    type="button"
                    className="download-btn"
                    onClick={() => handleExport("docx")}
                    disabled={exporting !== null}
                    style={{ marginRight: "8px" }}
                  >
                    {exporting === "docx" ? "Exporting..." : "Download DOCX"}
                  </button>
                </>
              )}
              <button
                type="button"
                className="download-btn"
                onClick={() => downloadMarkdown(active.filename, content)}
              >
                Download .md
              </button>
            </div>
            <div className="md-content">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
            </div>
          </>
        )}
      </div>
    </div>
  );
}