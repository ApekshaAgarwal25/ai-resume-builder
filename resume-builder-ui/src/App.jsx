import { useEffect, useState } from "react";
import Dashboard from "./pages/Dashboard.jsx";

export default function App() {
  const [theme, setTheme] = useState(
    () => localStorage.getItem("resume-builder-theme") || "light"
  );

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("resume-builder-theme", theme);
  }, [theme]);

  return (
    <div className="app-shell">
      <header className="app-header">
        <div>
          <span className="eyebrow">AI Resume Builder</span>
          <h1>Resume Desk</h1>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "16px" }}>
          <p className="tagline">
            Upload a profile and a job description, get back a tailored
            resume, an ATS audit, and a plan to close the gaps.
          </p>
          <button
            type="button"
            className="theme-toggle"
            onClick={() => setTheme((t) => (t === "light" ? "dark" : "light"))}
          >
            {theme === "light" ? "Dark mode" : "Light mode"}
          </button>
        </div>
      </header>

      <Dashboard />

      <footer className="app-footer">
        Resume Writer &middot; ATS Reviewer &middot; Career Coach &middot; Cover Letter &middot;
        Interview Coach — five agents, one crew.
      </footer>
    </div>
  );
}
