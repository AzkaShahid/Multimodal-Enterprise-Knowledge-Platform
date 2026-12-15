
from pathlib import Path

import pandas as pd
from docx import Document
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    PageBreak,
)

RAW = Path("data/raw")
RAW.mkdir(parents=True, exist_ok=True)


def create_pdf(filename, title, pages):
    styles = getSampleStyleSheet()
    story = []

    for index, paragraphs in enumerate(pages):
        if index > 0:
            story.append(PageBreak())

        story.append(
            Paragraph(title, styles["Title"])
        )

        for paragraph in paragraphs:
            story.append(
                Paragraph(paragraph, styles["BodyText"])
            )
            story.append(Spacer(1, 12))

    document = SimpleDocTemplate(str(RAW / filename))
    document.build(story)


def create_docx(filename, title, paragraphs):
    document = Document()
    document.add_heading(title, level=0)

    for paragraph in paragraphs:
        document.add_paragraph(paragraph)

    document.save(RAW / filename)


# HR policy
create_pdf(
    "employee_handbook.pdf",
    "Employee Handbook",
    [
        [
            "Annual Leave Policy",
            "Permanent employees receive 24 paid annual leave days.",
            "Employees receive 10 paid sick leave days per year.",
            "Annual leave requests must be submitted 7 days in advance.",
            "All leave requests require approval from the reporting manager.",
        ],
        [
            "Remote Work Policy",
            "Employees may work remotely up to 2 days per week.",
            "Core working hours are 10 AM to 4 PM.",
            "Remote access requires an approved company VPN.",
            "New employees complete a probation period of 90 days.",
        ],
    ],
)

# Finance policy
create_pdf(
    "finance_policy.pdf",
    "Financial Approval Policy",
    [
        [
            "Expenses below $500 require department manager approval.",
            "Expenses from $500 to $5,000 require finance manager approval.",
            "Expenses above $5,000 require CFO approval.",
            "Expense reimbursement requests must be submitted within 30 days.",
            "Standard vendor payment terms are 30 calendar days.",
        ]
    ],
)

# IT documentation
create_docx(
    "it_security_policy.docx",
    "IT Security Policy",
    [
        "Multi-factor authentication is mandatory for all employees.",
        "Passwords must contain at least 12 characters.",
        "Production databases are backed up every 6 hours.",
        "Critical security incidents must be reported within 30 minutes.",
        "The disaster recovery target is 4 hours.",
        "Access permissions are reviewed every 90 days.",
    ],
)

# Legal documentation
create_docx(
    "legal_compliance.docx",
    "Legal and Compliance Guidelines",
    [
        "All external vendors must sign a non-disclosure agreement.",
        "Commercial contracts require legal department approval.",
        "Financial records must be retained for 7 years.",
        "Personal information must only be processed for authorized purposes.",
        "Suspected data breaches must be reported to the compliance officer.",
    ],
)

# Operations data
inventory = pd.DataFrame([
    ["P001", "Laptop", 45, 15, "Warehouse A"],
    ["P002", "Monitor", 80, 20, "Warehouse A"],
    ["P003", "Keyboard", 12, 25, "Warehouse B"],
    ["P004", "Office Chair", 35, 10, "Warehouse B"],
    ["P005", "Router", 8, 12, "Warehouse A"],
], columns=[
    "product_id",
    "product_name",
    "stock_quantity",
    "reorder_level",
    "warehouse",
])

inventory.to_csv(
    RAW / "inventory_report.csv",
    index=False
)

# Sales documentation
(RAW / "sales_strategy.txt").write_text(
    "Quarterly Sales Strategy\n\n"
    "The quarterly revenue target is $250,000.\n"
    "The target lead conversion rate is 15%.\n"
    "Qualified leads must receive a response within 24 hours.\n"
    "Customer retention target is 90%.\n"
    "Sales performance is reviewed every Friday.",
    encoding="utf-8",
)

# Scanned business document for OCR
image = Image.new(
    "RGB",
    (1400, 900),
    color="white"
)

draw = ImageDraw.Draw(image)

try:
    heading_font = ImageFont.truetype("arial.ttf", 48)
    body_font = ImageFont.truetype("arial.ttf", 32)
except OSError:
    heading_font = ImageFont.load_default(size=48)
    body_font = ImageFont.load_default(size=32)

draw.rectangle(
    (40, 40, 1360, 860),
    outline="#334155",
    width=3
)

draw.text(
    (80, 90),
    "PURCHASE APPROVAL NOTICE",
    fill="#111827",
    font=heading_font,
)

lines = [
    "Reference: PO-2026-104",
    "Department: Operations",
    "Supplier: Nova Office Systems",
    "Approved Amount: $4,800",
    "Approval Status: APPROVED",
    "Approved By: Finance Manager",
    "Delivery Deadline: 20 December 2026",
]

for index, line in enumerate(lines):
    draw.text(
        (80, 210 + index * 75),
        line,
        fill="#111827",
        font=body_font,
    )

image.save(RAW / "purchase_approval.png")

print("Enterprise documents generated successfully.\n")

for path in sorted(RAW.iterdir()):
    print(f"{path.name}: {path.stat().st_size:,} bytes")
