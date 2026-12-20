from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
from xml.sax.saxutils import escape


def export_pdf(report: dict, review: dict, out: Path, overlay_png: Path | None = None) -> Path:
    ss = getSampleStyleSheet()
    h = ParagraphStyle("h", parent=ss["Heading2"], textColor=colors.HexColor("#2B4BC0"))
    body = ss["BodyText"]
    e = lambda s: escape(str(s if s is not None else "—"))
    st = [Paragraph("RadiaSense — Preliminary Imaging Report", ss["Title"]),
          Paragraph("Intelligent Imaging. Explainable Insights.", ss["Italic"]), Spacer(1, 6)]
    rows = [["Report ID", report["report_id"]], ["Scan ID", report["scan_id"]], ["Patient ref", e(report.get("patient_ref"))],
            ["Date", report["generated_at"]], ["Modality", report["modality"]], ["Model", e(report["model"])]]
    t = Table(rows, colWidths=[35 * mm, 130 * mm]); t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .3, colors.lightgrey), ("FONTSIZE", (0, 0), (-1, -1), 9)]))
    st += [t, Spacer(1, 8)]
    for title, key in [("Preliminary impression", "impression"), ("Explainability", "explainability"), ("Segmentation", "segmentation"),
                       ("Model limitations", "limitations")]:
        st += [Paragraph(title, h), Paragraph(e(report[key]), body)]
    st += [Paragraph("AI-generated findings", h)] + [Paragraph("• " + e(f), body) for f in report["findings"]] + [Paragraph(e(report["score_note"]), ss["Italic"])]
    if overlay_png and overlay_png.exists():
        st += [Paragraph("Grad-CAM overlay", h), Image(str(overlay_png), 70 * mm, 70 * mm)]
    status = review["review_status"].replace("_", " ").title()
    st += [Paragraph("Human review", h), Paragraph(f"Status: <b>{e(status)}</b>", body)]
    if review.get("reviewed_at"):
        st.append(Paragraph(f"Reviewed at {e(review['reviewed_at'])} — {e(review.get('review_comment') or '')}", body))
    st += [Spacer(1, 10), Paragraph(e(report["disclaimer"]), ParagraphStyle("d", parent=body, textColor=colors.HexColor("#B42318"), fontSize=8))]
    SimpleDocTemplate(str(out), pagesize=A4, title="RadiaSense Report").build(st)
    return out
