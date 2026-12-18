import { useState, useCallback } from "react";

function DropZone({ id, label, required, file, onFile, error }) {
  const [dragging, setDragging] = useState(false);
  const handleFiles = useCallback(
    (fileList) => {
      const picked = fileList?.[0];
      if (picked) onFile(picked);
    },
    [onFile]
  );
  return (
    <div className="field-group">
      <div className="field-label">
        <span>
          {label} {required && <span className="required">*</span>}
        </span>
      </div>
      <div
        className={`dropzone ${file ? "has-file" : ""} ${dragging ? "dragging" : ""}`}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          handleFiles(e.dataTransfer.files);
        }}
      >
        <input
          id={id}
          type="file"
          accept=".txt,.pdf,.docx"
          onChange={(e) => handleFiles(e.target.files)}
          aria-label={label}
        />
        <div className="dz-title">{file ? file.name : "Click or drop a file"}</div>
        {!file && <div className="dz-sub">.txt, .pdf, or .docx</div>}
      </div>
      {error && <div className="field-error">{error}</div>}
    </div>
  );
}

export default function UploadPanel({ onSubmit, onScoreSubmit, isLoading }) {
  const [mode, setMode] = useState("generate"); // "generate" | "score"

  const [profileFile, setProfileFile] = useState(null);
  const [jdFile, setJdFile] = useState(null);

  const [resumeFile, setResumeFile] = useState(null);
  const [scoreJdFile, setScoreJdFile] = useState(null); // optional in score mode

  const [errors, setErrors] = useState({});

  const handleSubmit = (e) => {
    e.preventDefault();
    const nextErrors = {};

    if (mode === "generate") {
      // Generate mode: both files are required - the Resume Writer agent
      // needs a job description to tailor toward.
      if (!profileFile) nextErrors.profile = "Student profile is required.";
      if (!jdFile) nextErrors.jd = "Job description is required.";
      setErrors(nextErrors);
      if (Object.keys(nextErrors).length > 0) return;
      onSubmit(profileFile, jdFile);
    } else {
      // Score mode: only the resume is required. Job description is
      // optional - if omitted, the backend scores against general ATS
      // best practices instead of one specific job's keywords.
      if (!resumeFile) nextErrors.resume = "Resume is required.";
      setErrors(nextErrors);
      if (Object.keys(nextErrors).length > 0) return;
      onScoreSubmit(resumeFile, scoreJdFile); // scoreJdFile may be null
    }
  };

  return (
    <form className="panel" onSubmit={handleSubmit}>
      <div className="panel-header">
        <h2>Inputs</h2>
      </div>

      <div className="mode-toggle">
        <button
          type="button"
          className={`mode-btn ${mode === "generate" ? "active" : ""}`}
          onClick={() => setMode("generate")}
        >
          Generate New
        </button>
        <button
          type="button"
          className={`mode-btn ${mode === "score" ? "active" : ""}`}
          onClick={() => setMode("score")}
        >
          Score Existing
        </button>
      </div>

      <div className="panel-body">
        {mode === "generate" ? (
          <>
            <DropZone
              id="profile-upload"
              label="Student Profile"
              required
              file={profileFile}
              onFile={(f) => {
                setProfileFile(f);
                setErrors((prev) => ({ ...prev, profile: null }));
              }}
              error={errors.profile}
            />
            <DropZone
              id="jd-upload"
              label="Job Description"
              required
              file={jdFile}
              onFile={(f) => {
                setJdFile(f);
                setErrors((prev) => ({ ...prev, jd: null }));
              }}
              error={errors.jd}
            />
            <button type="submit" className="submit-btn" disabled={isLoading}>
              {isLoading ? "Generating..." : "Generate Resume"}
            </button>
            <p className="form-note">
              Runs five AI agents in sequence — Resume Writer, ATS Reviewer,
              Career Coach, Cover Letter Writer, and Interview Coach — against
              your profile and the target job description. Takes 1–3 minutes
              (it pauses automatically if the free Groq rate limit is reached).
            </p>
          </>
        ) : (
          <>
            <DropZone
              id="resume-upload"
              label="Your Resume"
              required
              file={resumeFile}
              onFile={(f) => {
                setResumeFile(f);
                setErrors((prev) => ({ ...prev, resume: null }));
              }}
              error={errors.resume}
            />
            <DropZone
              id="score-jd-upload"
              label="Job Description (optional)"
              required={false}
              file={scoreJdFile}
              onFile={(f) => setScoreJdFile(f)}
              error={errors.scoreJd}
            />
            <button type="submit" className="submit-btn" disabled={isLoading}>
              {isLoading ? "Scoring..." : "Score Resume"}
            </button>
            <p className="form-note">
              Runs just the ATS Reviewer agent against your existing resume.
              Add a job description to score against that specific role, or
              leave it blank for a general ATS best-practices check. Takes
              about 10–20 seconds.
            </p>
          </>
        )}
      </div>
    </form>
  );
}
