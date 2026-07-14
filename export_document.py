"""
export_document.py
Converts the Markdown output from our agents (resume, cover letter, etc.)
into properly formatted PDF and DOCX files - not just a raw text dump.

Handles: #/##/### headers, bullet lines (-, *), bold (**text**), and plain
paragraphs. That covers everything our agents are prompted to produce.
"""

import io
import re

from docx import Document as DocxDocument
from docx.shared import Pt
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem


def _markdown_bold_to_html(text: str) -> str:
    """Converts **bold** to <b>bold</b> for reportlab's mini-HTML support."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)


def _parse_markdown_blocks(markdown_text: str):
    """
    Splits markdown into a flat list of (block_type, text) tuples:
    block_type is one of: h1, h2, h3, bullet, paragraph.
    Consecutive bullet lines are kept as separate 'bullet' entries so the
    renderers can group them into a single list.
    """
    blocks = []
    for raw_line in markdown_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("### "):
            blocks.append(("h3", line[4:].strip()))
        elif line.startswith("## "):
            blocks.append(("h2", line[3:].strip()))
        elif line.startswith("# "):
            blocks.append(("h1", line[2:].strip()))
        elif line.startswith(("- ", "* ")):
            blocks.append(("bullet", line[2:].strip()))
        elif line.startswith("---") or line.startswith("==="):
            continue  # skip horizontal rules
        elif line.startswith("|"):
            continue  # skip raw markdown table rows (not rendered in export)
        else:
            blocks.append(("paragraph", line))
    return blocks


def markdown_to_pdf_bytes(markdown_text: str, title: str = "Document") -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        leftMargin=0.85 * inch,
        rightMargin=0.85 * inch,
        title=title,
    )
    styles = getSampleStyleSheet()
    h1_style = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=17, spaceAfter=10)
    h2_style = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=13.5, spaceBefore=12, spaceAfter=6)
    h3_style = ParagraphStyle("H3", parent=styles["Heading3"], fontSize=11.5, spaceBefore=8, spaceAfter=4)
    body_style = ParagraphStyle("Body", parent=styles["Normal"], fontSize=10, leading=14, spaceAfter=6)
    bullet_style = ParagraphStyle("Bullet", parent=body_style, spaceAfter=2)

    story = []
    blocks = _parse_markdown_blocks(markdown_text)
    pending_bullets = []

    def flush_bullets():
        if pending_bullets:
            story.append(
                ListFlowable(
                    [ListItem(Paragraph(_markdown_bold_to_html(b), bullet_style)) for b in pending_bullets],
                    bulletType="bullet",
                    leftIndent=16,
                )
            )
            pending_bullets.clear()

    for block_type, text in blocks:
        if block_type == "bullet":
            pending_bullets.append(text)
            continue
        flush_bullets()
        safe_text = _markdown_bold_to_html(text)
        if block_type == "h1":
            story.append(Paragraph(safe_text, h1_style))
        elif block_type == "h2":
            story.append(Paragraph(safe_text, h2_style))
        elif block_type == "h3":
            story.append(Paragraph(safe_text, h3_style))
        else:
            story.append(Paragraph(safe_text, body_style))
    flush_bullets()

    if not story:
        story.append(Paragraph("(empty document)", body_style))

    doc.build(story)
    return buffer.getvalue()


def markdown_to_docx_bytes(markdown_text: str, title: str = "Document") -> bytes:
    doc = DocxDocument()
    doc.core_properties.title = title

    normal = doc.styles["Normal"]
    normal.font.size = Pt(11)
    normal.font.name = "Calibri"

    blocks = _parse_markdown_blocks(markdown_text)

    def add_runs_with_bold(paragraph, text: str):
        # Split on **bold** markers and alternate plain/bold runs.
        parts = re.split(r"(\*\*.+?\*\*)", text)
        for part in parts:
            if part.startswith("**") and part.endswith("**"):
                run = paragraph.add_run(part[2:-2])
                run.bold = True
            elif part:
                paragraph.add_run(part)

    for block_type, text in blocks:
        if block_type == "h1":
            doc.add_heading(text, level=1)
        elif block_type == "h2":
            doc.add_heading(text, level=2)
        elif block_type == "h3":
            doc.add_heading(text, level=3)
        elif block_type == "bullet":
            p = doc.add_paragraph(style="List Bullet")
            add_runs_with_bold(p, text)
        else:
            p = doc.add_paragraph()
            add_runs_with_bold(p, text)

    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()