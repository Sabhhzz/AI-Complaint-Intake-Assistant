from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch

doc = SimpleDocTemplate("/home/claude/aivoa/sample_documents/complaint_metformin_api.pdf",
                         pagesize=letter, topMargin=0.7*inch, bottomMargin=0.7*inch)
styles = getSampleStyleSheet()
title_style = ParagraphStyle("TitleX", parent=styles["Title"], fontSize=15, spaceAfter=4)
label_style = ParagraphStyle("Label", parent=styles["Normal"], fontSize=9, textColor=colors.grey)
body_style = ParagraphStyle("Body", parent=styles["Normal"], fontSize=10.5, leading=15)

story = []
story.append(Paragraph("CUSTOMER COMPLAINT NOTIFICATION", title_style))
story.append(Paragraph("MedChem Pharmaceuticals Pvt. Ltd. — Quality Assurance Department", label_style))
story.append(Spacer(1, 14))

meta_table = Table([
    ["Complaint Ref No.:", "MC-CMP-2026-0847", "Date Received:", "10-Sep-2026"],
    ["Reported By:", "Sunrise Bulk Drugs Distributors", "Contact:", "qa@sunrisebulk.example"],
], colWidths=[1.3*inch, 2.2*inch, 1.3*inch, 1.7*inch])
meta_table.setStyle(TableStyle([
    ("FONTSIZE", (0, 0), (-1, -1), 9.5),
    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
    ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
]))
story.append(meta_table)
story.append(Spacer(1, 16))

story.append(Paragraph("Product & Batch Details", styles["Heading3"]))
prod_table = Table([
    ["Product Name", "Metformin Hydrochloride API"],
    ["Product Strength / Grade", "IP/BP"],
    ["Batch / Lot Number", "MFH260712A"],
    ["Manufacturing Date", "12-Jul-2026"],
    ["Expiry Date", "11-Jul-2028"],
    ["Quantity Supplied", "500 kg (10 HDPE drums)"],
], colWidths=[2.2*inch, 4.3*inch])
prod_table.setStyle(TableStyle([
    ("FONTSIZE", (0, 0), (-1, -1), 10),
    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#dddddd")),
    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f7f7f7")),
    ("TOPPADDING", (0, 0), (-1, -1), 6),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ("LEFTPADDING", (0, 0), (-1, -1), 8),
]))
story.append(prod_table)
story.append(Spacer(1, 16))

story.append(Paragraph("Complaint Description", styles["Heading3"]))
story.append(Paragraph(
    "During incoming quality inspection at our facility, the above-referenced batch of "
    "Metformin Hydrochloride API was found to exhibit off-white to pale yellow discoloration "
    "in approximately 15% of the sampled drums, compared to the expected white to off-white "
    "crystalline powder appearance per specification. Loss on drying (LOD) results for the "
    "affected drums were also marginally outside the acceptable range (0.62% vs. specification "
    "limit of NMT 0.50%). No unusual odor was noted. The remaining drums from the batch "
    "conformed to visual and physical specifications. We are placing the affected drums on "
    "hold pending your investigation and request a formal CAPA response.",
    body_style
))
story.append(Spacer(1, 16))

story.append(Paragraph("Complaint Classification", styles["Heading3"]))
class_table = Table([
    ["Complaint Type", "Quality Defect — Appearance / Physical Parameter Deviation"],
    ["Complaint Date", "10-Sep-2026"],
    ["Quantity Affected", "75 kg (3 of 10 HDPE drums)"],
], colWidths=[2.2*inch, 4.3*inch])
class_table.setStyle(TableStyle([
    ("FONTSIZE", (0, 0), (-1, -1), 10),
    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#dddddd")),
    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f7f7f7")),
    ("TOPPADDING", (0, 0), (-1, -1), 6),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ("LEFTPADDING", (0, 0), (-1, -1), 8),
]))
story.append(class_table)
story.append(Spacer(1, 20))

story.append(Paragraph(
    "This notification is submitted in accordance with our Quality Agreement, Section 8 "
    "(Customer Complaint Handling). Please acknowledge receipt within 48 hours.",
    label_style
))

doc.build(story)
print("PDF created.")
