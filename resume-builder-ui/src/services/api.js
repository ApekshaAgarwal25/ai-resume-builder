const API_BASE_URL = "http://localhost:8000";

/**
 * Sends the two uploaded .txt files to the backend and returns the parsed
 * JSON result: { resume, ats_report, improvement_plan, ats_score }.
 * Throws an Error with a user-readable message on failure.
 */
export async function generateResume(studentProfileFile, jobDescriptionFile) {
  const formData = new FormData();
  formData.append("student_profile", studentProfileFile);
  formData.append("job_description", jobDescriptionFile);

  let response;
  try {
    response = await fetch(`${API_BASE_URL}/generate-resume`, {
      method: "POST",
      body: formData,
    });
  } catch (networkError) {
    throw new Error(
      "Can't reach the backend. Make sure the FastAPI server is running " +
        "(uvicorn api:app --reload --port 8000)."
    );
  }

  if (!response.ok) {
    let detail = `Request failed with status ${response.status}.`;
    try {
      const body = await response.json();
      if (body?.detail) detail = body.detail;
    } catch {
      // response wasn't JSON, keep the generic message
    }
    throw new Error(detail);
  }

  return response.json();
}

/**
 * Scores an existing resume without generating a new one first - runs only
 * the ATS Reviewer agent on the backend. jobDescriptionFile is optional: if
 * omitted, the resume is scored against general ATS best practices instead
 * of one specific job's keywords. Returns { resume, ats_report, ats_score }.
 * Throws an Error with a user-readable message on failure.
 */
export async function scoreResume(resumeFile, jobDescriptionFile) {
  const formData = new FormData();
  formData.append("resume", resumeFile);
  if (jobDescriptionFile) {
    formData.append("job_description", jobDescriptionFile);
  }

  let response;
  try {
    response = await fetch(`${API_BASE_URL}/score-resume`, {
      method: "POST",
      body: formData,
    });
  } catch (networkError) {
    throw new Error(
      "Can't reach the backend. Make sure the FastAPI server is running " +
        "(uvicorn api:app --reload --port 8000)."
    );
  }

  if (!response.ok) {
    let detail = `Request failed with status ${response.status}.`;
    try {
      const body = await response.json();
      if (body?.detail) detail = body.detail;
    } catch {
      // response wasn't JSON, keep the generic message
    }
    throw new Error(detail);
  }

  return response.json();
}

/**
 * Requests a properly formatted PDF or DOCX version of a Markdown document
 * (resume, cover letter) from the backend and returns it as a Blob.
 */
export async function exportDocument(content, title, format) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}/export`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ content, title, format }),
    });
  } catch (networkError) {
    throw new Error("Can't reach the backend. Make sure the FastAPI server is running.");
  }

  if (!response.ok) {
    let detail = `Export failed with status ${response.status}.`;
    try {
      const body = await response.json();
      if (body?.detail) detail = body.detail;
    } catch {
      // response wasn't JSON, keep the generic message
    }
    throw new Error(detail);
  }

  return response.blob();
}

/**
 * Phase 3 - AI Job Search. Sends the resume + (optionally empty) job
 * description to the backend, which queries Adzuna and returns listings
 * sorted by relevance (match score).
 */
export async function searchJobs(resumeText, jobDescriptionText, location, experience) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}/search-jobs`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        resume_text: resumeText,
        job_description_text: jobDescriptionText,
        location,
        experience,
      }),
    });
  } catch (networkError) {
    throw new Error(
      "Can't reach the backend. Make sure the FastAPI server is running."
    );
  }

  if (!response.ok) {
    let detail = `Request failed with status ${response.status}.`;
    try {
      const body = await response.json();
      if (body?.detail) detail = body.detail;
    } catch {
      // response wasn't JSON, keep the generic message
    }
    throw new Error(detail);
  }

  return response.json();
}
