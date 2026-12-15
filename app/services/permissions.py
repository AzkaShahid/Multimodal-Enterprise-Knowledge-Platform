
from sqlalchemy import select, or_

from app.db.models import (
    Document,
    DocumentPermission,
)


def accessible_documents_query(user):
    query = select(Document).where(
        Document.status == "READY"
    )

    if not user.is_active:
        return query.where(False)

    if user.role == "ADMIN":
        return query

    shared_ids = select(
        DocumentPermission.document_id
    ).where(
        DocumentPermission.user_id == user.id
    )

    return query.where(
        or_(
            Document.owner_id == user.id,
            Document.visibility == "COMPANY",
            (
                (Document.visibility == "DEPARTMENT")
                & (Document.department == user.department)
            ),
            Document.id.in_(shared_ids),
        )
    )


def get_allowed_document_ids(db, user):
    documents = db.scalars(
        accessible_documents_query(user)
    ).all()

    return {document.id for document in documents}


def can_read_document(db, user, document_id):
    query = accessible_documents_query(user).where(
        Document.id == document_id
    )

    return db.scalar(query) is not None


def can_manage_document(user, document):
    if not user.is_active:
        return False

    return (
        user.role == "ADMIN"
        or (
            user.role == "MANAGER"
            and document.owner_id == user.id
        )
    )
