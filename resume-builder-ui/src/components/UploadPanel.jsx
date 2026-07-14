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

export default function UploadPanel({ onSubmit, isLoading }) {
  const [profileFile, setProfileFile] = useState(null);
  const [jdFile, setJdFile] = useState(null);
  const [errors, setErrors] = useState({});

  const handleSubmit = (e) => {
    e.preventDefault();
    const nextErrors = {};
    if (!profileFile) nextErrors.profile = "Student profile is required.";
    if (!jdFile) nextErrors.jd = "Job description is required.";
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) return;
    onSubmit(profileFile, jdFile);
  };

  return (
    <form className="panel" onSubmit={handleSubmit}>
      <div className="panel-header">
        <h2>Inputs</h2>
      </div>
      <div className="panel-body">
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
          Runs three AI agents in sequence — Resume Writer, ATS Reviewer, and
          Career Coach — against your profile and the target job description.
          Takes 30–90 seconds.
        </p>
      </div>
    </form>
  );
}