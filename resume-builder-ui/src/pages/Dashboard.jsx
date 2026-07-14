import { useState } from "react";
import UploadPanel from "../components/UploadPanel.jsx";
import ResultsTabs from "../components/ResultsTabs.jsx";
import LoadingSpinner from "../components/LoadingSpinner.jsx";
import { generateResume } from "../services/api.js";

export default function Dashboard() {
  const [status, setStatus] = useState("idle"); // idle | loading | success | error
  const [results, setResults] = useState(null);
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
      setStatus("success");
    } catch (err) {
      setErrorMessage(err.message || "Something went wrong.");
      setStatus("error");
    }
  };

  return (
    <div className="dashboard-grid">
      <UploadPanel onSubmit={handleSubmit} isLoading={status === "loading"} />

      <div>
        {status === "error" && <div className="error-banner">{errorMessage}</div>}

        {status === "loading" && (
          <div className="panel">
            <LoadingSpinner label="Resume Writer -> ATS Reviewer -> Career Coach..." />
          </div>
        )}

        {status === "success" && results && (
          <ResultsTabs results={results} jobDescriptionText={jobDescriptionText} />
        )}

        {status === "idle" && (
          <div className="panel">
            <div className="empty-state">
              <h3>No report yet</h3>
              <p>
                Upload a student profile and job description on the left, then
                generate a resume to see it scored here.
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}