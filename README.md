# Nexus AI — Multimodal Enterprise Knowledge Platform

A full-stack AI knowledge platform combining traditional Machine Learning, Multimodal AI and Advanced RAG to deliver intelligent, secure and evidence-grounded enterprise knowledge retrieval.

## Key Features

- Multimodal document processing — PDF, DOCX, CSV, TXT and images.
- OCR and vision-language document extraction.
- ML-based document classification and clustering.
- Hybrid retrieval using Dense Search, BM25 and RRF.
- Cross-encoder reranking and cross-document reasoning.
- Evidence-grounded answers with source citations.
- JWT authentication, RBAC and document-level permissions.
- Dynamic document indexing, conversation management and audit logging.
- Interactive analytics dashboard.

## Tech Stack

| Category | Technologies |
|---|---|
| Frontend | React, Tailwind CSS, Vite, Recharts |
| Backend | Python, FastAPI, SQLAlchemy, Alembic |
| Machine Learning | Scikit-learn, TF-IDF, SVM, Logistic Regression, Naive Bayes, K-means |
| Generative AI | Ollama, Qwen, Qwen Vision |
| Retrieval | Sentence Transformers, BM25, RRF, Cross-Encoder |
| Databases | PostgreSQL, Qdrant |
| Security | JWT, Argon2, RBAC |
| Testing | Pytest |

## System Architecture

```mermaid
flowchart TD
    A[Enterprise Documents] --> B[OCR and Vision AI]
    B --> C[ML Classification]
    C --> D[Chunking and Embeddings]
    D --> E[Qdrant Vector DB]
    F[React Frontend] --> G[FastAPI]
    G --> H[PostgreSQL and RBAC]
    H --> I[Authorized Hybrid Retrieval]
    E --> I
    I --> J[RRF and Reranking]
    J --> K[Local LLM]
    K --> L[Answer and Citations]
    L --> F
```

## Application Screenshots

### Knowledge Dashboard

![Dashboard](screenshots/dashboard.png)

### AI Assistant — Cross-Document Reasoning

![AI Assistant](screenshots/cross-document-reasoning.png)

### Multimodal Document Management

![Documents](screenshots/documents.png)

### Role-Based Document Access

![Access Control](screenshots/access-control.png)

### Prompt Injection and Insufficient Evidence Handling

![AI Security](screenshots/prompt-injection.png)

### Secure Authentication

![Login](screenshots/login.png)

## Evaluation Results

| Metric | Result |
|---|---:|
| Automated tests passed | 163 |
| RAG benchmark questions | 24 |
| Response status accuracy | 100% |
| Expected term coverage | 97.37% |
| Citation source recall | 100% |
| Correct abstention rate | 100% |
| Average response time | 41.74s |

Evaluated on a synthetic enterprise knowledge base using local AI models. Classification and numerical reasoning limitations remain.

## Getting Started

Configure PostgreSQL, Ollama, Tesseract OCR and `.env` before running the application. Generate the dataset and train the ML models using the provided scripts.

**Backend**

```bash
pip install -r requirements.txt
alembic upgrade head
python -m scripts.seed_database
python -m scripts.import_knowledge_base
python -m uvicorn app.main:app --port 8000
```

**Frontend**

```bash
cd frontend
npm install
npm run dev
```

## Author

**Azka Shahid — AI/ML Engineer & Full-Stack Developer**

Independently developed as an end-to-end AI engineering portfolio project.
