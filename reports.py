from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from xml.sax.saxutils import escape
from datetime import datetime

def build_pdf_report(patient,records,findings):
    buf=BytesIO()
    doc=SimpleDocTemplate(buf,pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=17*mm,bottomMargin=17*mm)
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name="SmallGrey",parent=styles["Normal"],fontSize=8,textColor=colors.HexColor("#64748b"),leading=11))
    story=[]
    story.append(Paragraph("<b>CLINCHECK AI | Medical Record Reconciliation Report</b>",styles["Title"]))
    story.append(Paragraph("Intelligent Medical Record Reconciliation & Clinical Data Integrity Platform",styles["Normal"]))
    story.append(Spacer(1,8))
    story.append(Paragraph("<b>Prototype report — not a diagnosis or medical advice</b>",styles["Heading3"]))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} | Patient ID: {escape(patient['patient_id'])} | Display name: {escape(patient['display_name'])}",styles["Normal"]))
    story.append(Spacer(1,10))
    story.append(Paragraph("1. Documents reviewed",styles["Heading2"]))
    data=[["Document","Type","Extraction method"]]
    for item in records:
        d=item["document"]
        data.append([d["filename"],d["doc_type"],d["extraction_method"] or "Not recorded"])
    if len(data)==1: data.append(["No documents linked","—","—"])
    t=Table(data,colWidths=[75*mm,35*mm,65*mm],repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#123047")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),.3,colors.HexColor("#cbd5e1")),("FONTSIZE",(0,0),(-1,-1),8),("VALIGN",(0,0),(-1,-1),"TOP"),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f1f5f9")])]))
    story.append(t); story.append(Spacer(1,12))
    story.append(Paragraph("2. Findings requiring review",styles["Heading2"]))
    if not findings:
        story.append(Paragraph("No configured rule-based review flags were detected. This does not establish that the records are complete or clinically safe.",styles["Normal"]))
    for f in findings:
        block=[Paragraph(f"<b>{escape(f['severity'])} — {escape(f['title'])}</b>",styles["Heading3"]),
               Paragraph(escape(f["explanation"]),styles["Normal"]),
               Paragraph("<b>Evidence:</b> "+escape(" | ".join(f["evidence"])),styles["SmallGrey"]),
               Paragraph("<b>Suggested review:</b> "+escape(f["next_step"]),styles["Normal"]),
               Spacer(1,7)]
        story.append(KeepTogether(block))
    story.append(Spacer(1,10))
    story.append(Paragraph("Important limitations",styles["Heading2"]))
    story.append(Paragraph("This prototype uses text extraction and heuristic rules. Findings may be incomplete or incorrect. OCR and parsing can miss or misread information. A flag is not a diagnosis, and absence of a flag is not proof of safety. Qualified healthcare professionals must verify original records and make all clinical decisions. Prototype evaluation should use synthetic or de-identified data.",styles["Normal"]))
    doc.build(story)
    return buf.getvalue()
