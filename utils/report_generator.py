from io import BytesIO
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,KeepTogether


def build_report(patient, booking, doctor_name, results) -> bytes:
    buffer=BytesIO()
    doc=SimpleDocTemplate(buffer,pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=17*mm,bottomMargin=18*mm,title=f"PathoInsight report {booking.booking_code}")
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name="PIHeading",parent=styles["Heading1"],textColor=colors.HexColor("#204a87"),fontSize=20,spaceAfter=4))
    styles.add(ParagraphStyle(name="PIHint",parent=styles["BodyText"],textColor=colors.HexColor("#64748b"),fontSize=8,leading=11))
    story=[Paragraph("PathoInsight · Laboratory Report",styles["PIHeading"]),Paragraph("Laboratory workflow document · reviewed by authorized personnel",styles["PIHint"]),Spacer(1,9*mm)]
    info=[["Patient",patient.full_name,"Patient ID",patient.patient_code],["Booking",booking.booking_code,"Collected",booking.booked_at.strftime("%d %b %Y, %H:%M")],["Referring clinician",doctor_name or "Not specified","Generated",datetime.now().strftime("%d %b %Y, %H:%M")]]
    table=Table(info,colWidths=[29*mm,62*mm,30*mm,53*mm])
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(0,-1),colors.HexColor("#eef4ff")),("BACKGROUND",(2,0),(2,-1),colors.HexColor("#eef4ff")),("TEXTCOLOR",(0,0),(-1,-1),colors.HexColor("#24344e")),("FONTNAME",(0,0),(-1,-1),"Helvetica"),("FONTSIZE",(0,0),(-1,-1),8),("GRID",(0,0),(-1,-1),.4,colors.HexColor("#dce5f1")),("VALIGN",(0,0),(-1,-1),"MIDDLE"),("TOPPADDING",(0,0),(-1,-1),8),("BOTTOMPADDING",(0,0),(-1,-1),8)]))
    story += [table,Spacer(1,8*mm),Paragraph("Verified test results",styles["Heading2"])]
    rows=[["Test","Result","Unit","Reference text","Workflow annotation"]]
    for test,result in results:
        rows.append([test.name,result.result_value,result.unit or "—",result.reference_range or "—",result.flag or "—"])
    result_table=Table(rows,repeatRows=1,colWidths=[40*mm,24*mm,18*mm,48*mm,44*mm])
    result_table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#eaf1ff")),("TEXTCOLOR",(0,0),(-1,0),colors.HexColor("#26416e")),("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("FONTSIZE",(0,0),(-1,-1),7.4),("GRID",(0,0),(-1,-1),.35,colors.HexColor("#dce5f1")),("VALIGN",(0,0),(-1,-1),"TOP"),("TOPPADDING",(0,0),(-1,-1),7),("BOTTOMPADDING",(0,0),(-1,-1),7)]))
    story += [result_table,Spacer(1,9*mm),Paragraph("Important information",styles["Heading2"]),Paragraph("This document presents laboratory observations entered and verified in the PathoInsight system. It does not provide a diagnosis or treatment recommendation. Reference intervals are configurable and must be established for the local laboratory, assay, and patient population by authorized laboratory personnel. Interpret results with the responsible clinician and clinical context.",styles["BodyText"]),Spacer(1,7*mm),Paragraph("Synthetic demo data, when present, is fictional and for software demonstration only.",styles["PIHint"])]
    doc.build(story)
    return buffer.getvalue()
