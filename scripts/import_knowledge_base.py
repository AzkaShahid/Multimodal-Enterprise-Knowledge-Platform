
import os
from pathlib import Path

from sqlalchemy import select

from app.core.config import settings
from app.db.models import User
from app.db.session import SessionLocal
from app.vectorstore.qdrant_store import QdrantStore
from app.services.document_service import (
    create_document,
    DuplicateDocumentError,
)


DOCUMENT_SCOPES = {
    "employee_handbook.pdf": ("HR", "COMPANY"),
    "finance_policy.pdf": ("Finance", "DEPARTMENT"),
    "it_security_policy.docx": ("IT", "DEPARTMENT"),
    "legal_compliance.docx": ("Legal", "DEPARTMENT"),
    "inventory_report.csv": ("Operations", "DEPARTMENT"),
    "sales_strategy.txt": ("Sales", "DEPARTMENT"),
    "purchase_approval.png": ("Operations", "DEPARTMENT"),
    "scanned_facility_policy.pdf": (
        "Operations", "COMPANY"
    ),
}


def main():
    os.environ["NEXUS_VISION_ENABLED"] = str(
        settings.nexus_vision_enabled
    ).lower()

    os.environ["NEXUS_VISION_MODEL"] = (
        settings.nexus_vision_model
    )

    os.environ["OLLAMA_URL"] = settings.ollama_url

    with SessionLocal() as db:
        admin = db.scalar(
            select(User).where(
                User.email == "admin@nexus.local"
            )
        )

        if not admin:
            raise RuntimeError(
                "Run seed_database first"
            )

        with QdrantStore(
            collection_name="enterprise_backend_v1"
        ) as store:

            for filename, scope in DOCUMENT_SCOPES.items():
                path = Path("data/raw") / filename

                if not path.exists():
                    print("Missing:", filename)
                    continue

                department, visibility = scope

                try:
                    document = create_document(
                        db=db,
                        store=store,
                        owner=admin,
                        filename=filename,
                        content=path.read_bytes(),
                        upload_directory=(
                            settings.upload_directory
                        ),
                        department=department,
                        visibility=visibility,
                    )

                    print(
                        filename,
                        document.status,
                        f"chunks={document.chunk_count}",
                    )

                except DuplicateDocumentError:
                    print("Skipped duplicate:", filename)

            print("Total indexed vectors:", store.count())


if __name__ == "__main__":
    main()
