import io
import re
import textwrap

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from .engine.models import MatchResult


def gap_report_pdf(matches: list[MatchResult]) -> bytes:
    stream = io.BytesIO()
    pdf = canvas.Canvas(stream, pagesize=letter)
    width, height = letter
    y = height - 52
    lines = ["ScholarPath - Eligibility and Gap Report", "Generated from the current catalog", ""]
    for result in matches:
        lines.append(f"{result.scholarship_name} - {result.overall.value}")
        lines.append(f"Deadline: {result.deadline or 'Not stated'} | Verified: {result.verified_at or 'Unknown'}")
        for criterion in result.criteria:
            lines.append(f"  {criterion.status.value}: {criterion.kind} - {criterion.reason}")
            lines.append(f"  Source: {criterion.source_quote} ({criterion.source_url})")
        lines.append("")
    for item in lines:
        for wrapped in textwrap.wrap(item, 98) or [""]:
            if y < 45:
                pdf.showPage()
                y = height - 52
            safe = wrapped.encode("latin-1", "replace").decode("latin-1")
            pdf.drawString(42, y, safe)
            url = re.search(r"https://[^\s)]+", wrapped)
            if url:
                x1 = 42 + pdf.stringWidth(safe[: url.start()], "Helvetica", 10)
                x2 = 42 + pdf.stringWidth(safe, "Helvetica", 10)
                pdf.linkURL(url.group(0), (x1, y - 2, x2, y + 10), relative=0, thickness=0)
            y -= 15
    pdf.save()
    return stream.getvalue()
