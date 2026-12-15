
import random
from pathlib import Path

import pandas as pd

random.seed(42)

OUTPUT = Path("data/datasets")
OUTPUT.mkdir(parents=True, exist_ok=True)

department_topics = {
    "HR": [
        "employee onboarding and orientation",
        "annual performance appraisal",
        "paid leave and attendance",
        "recruitment and candidate interviews",
        "employee benefits and compensation",
        "workplace conduct and disciplinary action",
        "staff training and professional development",
        "employee grievance resolution",
        "remote work and flexible schedules",
        "employee termination and exit interviews",
    ],
    "Finance": [
        "invoice payment and reconciliation",
        "annual budget allocation",
        "financial statement preparation",
        "expense reimbursement",
        "accounts payable and receivable",
        "quarterly revenue forecasting",
        "tax reporting and compliance",
        "cash flow management",
        "capital expenditure approval",
        "internal financial audit",
    ],
    "IT": [
        "network security and firewall configuration",
        "database backup and disaster recovery",
        "software deployment and version control",
        "user authentication and access management",
        "server monitoring and incident response",
        "API integration and system architecture",
        "vulnerability assessment and patching",
        "cloud infrastructure management",
        "technical support and troubleshooting",
        "data encryption and endpoint security",
    ],
    "Legal": [
        "contract review and legal obligations",
        "non-disclosure agreements",
        "intellectual property protection",
        "regulatory compliance requirements",
        "data privacy and consent",
        "commercial dispute resolution",
        "vendor contractual agreements",
        "corporate governance policies",
        "legal risk assessment",
        "document retention requirements",
    ],
    "Operations": [
        "inventory management and stock control",
        "supplier performance evaluation",
        "warehouse logistics and distribution",
        "production quality assurance",
        "procurement and purchase orders",
        "equipment maintenance schedules",
        "supply chain optimization",
        "delivery and shipment tracking",
        "operational process improvement",
        "resource planning and scheduling",
    ],
    "Sales": [
        "customer acquisition and lead generation",
        "sales pipeline and opportunity tracking",
        "marketing campaign performance",
        "customer relationship management",
        "product pricing and sales strategy",
        "market segmentation and analysis",
        "customer retention programs",
        "sales conversion and revenue targets",
        "brand awareness and digital advertising",
        "customer feedback and satisfaction",
    ],
}

templates = [
    "This document outlines the requirements for {topic}. "
    "Responsible personnel must complete the required activities "
    "and maintain supporting records.",

    "The quarterly review identified improvements needed in {topic}. "
    "All findings must be documented and reviewed by management.",

    "The organization has established procedures concerning {topic}. "
    "Exceptions require written approval from authorized personnel.",

    "This internal report evaluates current practices related to {topic}. "
    "Corrective actions should be completed before the next review.",

    "Employees must follow the approved guidelines for {topic}. "
    "Relevant records must be updated and securely maintained.",

    "The management committee has reviewed {topic}. "
    "Implementation progress will be assessed during monthly meetings.",

    "The following recommendations address {topic}. "
    "Responsible teams must verify compliance and report any issues.",

    "A recent assessment of {topic} highlighted several risks. "
    "Mitigation measures and follow-up activities are required.",

    "This operational notice provides updated guidance on {topic}. "
    "All affected stakeholders should acknowledge the changes.",

    "The annual review covers policies associated with {topic}. "
    "Evidence of implementation must be available for inspection.",
]

document_types = [
    "Policy",
    "Report",
    "Guideline",
    "Procedure",
    "Internal Memo",
]

records = []
document_id = 1

for department, topics in department_topics.items():
    for topic_index, topic in enumerate(topics):
        for template in templates:
            doc_type = random.choice(document_types)

            records.append({
                "document_id": f"DOC-{document_id:04d}",
                "title": f"{doc_type}: {topic.title()}",
                "text": template.format(topic=topic),
                "department": department,
                "document_type": doc_type,
                "topic_group": f"{department}-{topic_index}",
            })

            document_id += 1

df = pd.DataFrame(records)

df = df.sample(
    frac=1,
    random_state=42
).reset_index(drop=True)

output_file = OUTPUT / "enterprise_documents.csv"

df.to_csv(output_file, index=False)

print("Dataset generated successfully.")
print("Total documents:", len(df))
print("\nDepartment distribution:")
print(df["department"].value_counts())
print("\nDuplicate texts:", df["text"].duplicated().sum())
print("Missing values:", df.isnull().sum().sum())
print("\nSaved to:", output_file)
