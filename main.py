"""
main.py
CLI entry point.

Reads inputs/student_profile.txt and inputs/job_description.txt, runs the
CrewAI pipeline, and writes resume.md, ats_report.md, improvement_plan.md,
cover_letter.md and interview_questions.md into the output/ folder.

Usage:
    python main.py
"""

import os
from crew import run_crew

INPUTS_DIR = "inputs"
OUTPUT_DIR = "output"


def read_file(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    profile_path = os.path.join(INPUTS_DIR, "student_profile.txt")
    jd_path = os.path.join(INPUTS_DIR, "job_description.txt")

    if not os.path.exists(profile_path) or not os.path.exists(jd_path):
        raise FileNotFoundError(
            f"Make sure {profile_path} and {jd_path} exist before running."
        )

    student_profile = read_file(profile_path)
    job_description = read_file(jd_path)

    print("Running AI Resume Builder crew (Resume Writer -> ATS Reviewer -> Career Coach -> Cover Letter -> Interview Coach)...\n")
    results = run_crew(student_profile, job_description)

    # CrewAI's output_file on each Task already writes these, but we write
    # them again here explicitly so main.py works even if that option changes.
    with open(os.path.join(OUTPUT_DIR, "resume.md"), "w", encoding="utf-8") as f:
        f.write(results["resume"])
    with open(os.path.join(OUTPUT_DIR, "ats_report.md"), "w", encoding="utf-8") as f:
        f.write(results["ats_report"])
    with open(os.path.join(OUTPUT_DIR, "improvement_plan.md"), "w", encoding="utf-8") as f:
        f.write(results["improvement_plan"])
    with open(os.path.join(OUTPUT_DIR, "cover_letter.md"), "w", encoding="utf-8") as f:
        f.write(results["cover_letter"])
    with open(os.path.join(OUTPUT_DIR, "interview_questions.md"), "w", encoding="utf-8") as f:
        f.write(results["interview_questions"])

    print("\nDone. Outputs written to the output/ folder:")
    print("  - output/resume.md")
    print("  - output/ats_report.md")
    print("  - output/improvement_plan.md")
    print("  - output/cover_letter.md")
    print("  - output/interview_questions.md")


if __name__ == "__main__":
    main()
