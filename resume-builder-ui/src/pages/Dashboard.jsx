import { useState } from "react";
import UploadPanel from "../components/UploadPanel.jsx";
import ResultsTabs from "../components/ResultsTabs.jsx";
import LoadingSpinner from "../components/LoadingSpinner.jsx";
import { generateResume, scoreResume } from "../services/api.js";

export default function Dashboard() {
  const [status, setStatus] = useState("idle"); // idle | loading | success | error
  const [results, setResults] = useState(null);
  const [resultMode, setResultMode] = useState("generate"); // "generate" | "score"
  const [errorMessage, setErrorMessage] = useState("");
  const [jobDescriptionText, setJobDescriptionText] = useState("");

  const handleSubmit = async (profileFile, jdFile) => {
    setStatus("loading");
    setErrorMessage("");
    try {
      const jdText = await jdFile.text();
      setJobDescriptionText(jdText);
      const data = await generateResume(profileFile, jdFile);
      setResults(data);
      setResultMode("generate");
      setStatus("success");
    } catch (err) {
      setErrorMessage(err.message || "Something went wrong.");
      setStatus("error");
    }
  };

  const handleScoreSubmit = async (resumeFile, jdFile) => {
    setStatus("loading");
    setErrorMessage("");
    try {
      // jdFile is optional in score mode - only read it if it was provided.
      const jdText = jdFile ? await jdFile.text() : "";
      setJobDescriptionText(jdText);
      const data = await scoreResume(resumeFile, jdFile);
      setResults(data);
      setResultMode("score");
      setStatus("success");
    } catch (err) {
      setErrorMessage(err.message || "Something went wrong.");
      setStatus("error");
    }
  };

  return (
    <div className="dashboard-grid">
      <UploadPanel
        onSubmit={handleSubmit}
        onScoreSubmit={handleScoreSubmit}
        isLoading={status === "loading"}
      />
      <div>
        {status === "error" && <div className="error-banner">{errorMessage}</div>}
        {status === "loading" && (
          <div className="panel">
            <LoadingSpinner
              label={
                resultMode === "score"
                  ? "ATS Reviewer scoring your resume..."
                  : "Resume Writer -> ATS Reviewer -> Career Coach..."
              }
            />
          </div>
        )}
        {status === "success" && results && (
          <ResultsTabs
            results={results}
            jobDescriptionText={jobDescriptionText}
            mode={resultMode}
          />
        )}
        {status === "idle" && (
          <div className="panel">
            <div className="empty-state">
              <h3>No report yet</h3>
              <p>
                Upload a student profile and job description on the left, then
                generate a resume to see it scored here. Or switch to "Score
                Existing" to check an ATS score for a resume you already have.
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
