
from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
    Form,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import (
    get_current_user,
    require_roles,
    get_vector_store,
    get_pipeline_lock,
)
from app.core.config import settings
from app.db.models import (
    Document,
    DocumentPermission,
    User,
)
from app.db.session import get_db
from app.schemas import (
    Visibility,
    Department,
    PermissionRequest,
    DocumentAccessUpdate,
)
from app.services.permissions import (
    accessible_documents_query,
    can_manage_document,
)
from app.services.document_service import (
    create_document,
    serialize_document,
    DuplicateDocumentError,
)
from app.services.audit_service import log_event
from fastapi.responses import FileResponse

from app.services.permissions import can_read_document

router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)


def managed_document(db, user, document_id):
    document = db.get(Document, document_id)

    if not document or not can_manage_document(
        user, document
    ):
        raise HTTPException(
            status_code=404,
            detail="Document not found",
        )

    return document


def validate_scope(user, visibility, department):
    if user.role != "ADMIN":
        if visibility == "COMPANY":
            raise HTTPException(
                status_code=403,
                detail="Only admins can publish company documents",
            )

        if department != user.department:
            raise HTTPException(
                status_code=403,
                detail="Cannot assign another department",
            )


@router.get("")
def list_documents(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    documents = db.scalars(
        accessible_documents_query(user).order_by(
            Document.created_at.desc()
        )
    ).all()

    return [
        serialize_document(document)
        for document in documents
    ]


@router.get("/managed")
def list_managed_documents(
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles("ADMIN", "MANAGER")
    ),
):
    query = select(Document)

    if user.role != "ADMIN":
        query = query.where(
            Document.owner_id == user.id
        )

    documents = db.scalars(query).all()

    return [
        serialize_document(document)
        for document in documents
    ]


@router.post("/upload", status_code=201)
def upload_document(
    file: UploadFile = File(...),
    visibility: Visibility = Form("PRIVATE"),
    department: Department | None = Form(None),
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles("ADMIN", "MANAGER")
    ),
    store=Depends(get_vector_store),
    lock=Depends(get_pipeline_lock),
):
    department = department or user.department

    validate_scope(
        user, visibility, department
    )

    max_bytes = settings.max_upload_mb * 1024 * 1024

    content = file.file.read(max_bytes + 1)

    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail="File exceeds upload limit",
        )

    with lock:
        try:
            document = create_document(
                db=db,
                store=store,
                owner=user,
                filename=file.filename or "upload",
                content=content,
                upload_directory=settings.upload_directory,
                visibility=visibility,
                department=department,
            )

        except DuplicateDocumentError:
            raise HTTPException(
                status_code=409,
                detail="Document cannot be uploaded",
            )

        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail=str(error),
            )

    return serialize_document(document)


@router.patch("/{document_id}/access")
def update_access(
    document_id: str,
    payload: DocumentAccessUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    lock=Depends(get_pipeline_lock),
):
    with lock:
        document = managed_document(
            db, user, document_id
        )

        validate_scope(
            user,
            payload.visibility,
            payload.department,
        )

        document.visibility = payload.visibility
        document.department = payload.department

        log_event(
            db,
            "DOCUMENT_ACCESS_UPDATED",
            user_id=user.id,
            resource_id=document.id,
        )

        db.commit()

    return serialize_document(document)


@router.post("/{document_id}/permissions")
def grant_permission(
    document_id: str,
    payload: PermissionRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("ADMIN")),
    lock=Depends(get_pipeline_lock),
):
    with lock:
        document = managed_document(
            db, admin, document_id
        )

        target = db.get(User, payload.user_id)

        if not target or not target.is_active:
            raise HTTPException(
                status_code=404,
                detail="User not found",
            )

        permission = db.scalar(
            select(DocumentPermission).where(
                DocumentPermission.document_id
                == document.id,
                DocumentPermission.user_id
                == target.id,
            )
        )

        if not permission:
            db.add(
                DocumentPermission(
                    document_id=document.id,
                    user_id=target.id,
                )
            )

            log_event(
                db,
                "DOCUMENT_PERMISSION_GRANTED",
                user_id=admin.id,
                resource_id=document.id,
                details={"target_user_id": target.id},
            )

            db.commit()

    return {"status": "GRANTED"}


@router.delete(
    "/{document_id}/permissions/{user_id}"
)
def revoke_permission(
    document_id: str,
    user_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("ADMIN")),
    lock=Depends(get_pipeline_lock),
):
    with lock:
        managed_document(db, admin, document_id)

        permission = db.scalar(
            select(DocumentPermission).where(
                DocumentPermission.document_id
                == document_id,
                DocumentPermission.user_id == user_id,
            )
        )

        if permission:
            db.delete(permission)

            log_event(
                db,
                "DOCUMENT_PERMISSION_REVOKED",
                user_id=admin.id,
                resource_id=document_id,
                details={"target_user_id": user_id},
            )

            db.commit()

    return {"status": "REVOKED"}


@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    store=Depends(get_vector_store),
    lock=Depends(get_pipeline_lock),
):
    with lock:
        document = managed_document(
            db, user, document_id
        )

        # Disable retrieval before removing vectors.
        document.status = "DELETING"
        db.commit()

        try:
            store.delete_document(document.id)

            Path(document.source_path).unlink(
                missing_ok=True
            )

            log_event(
                db,
                "DOCUMENT_DELETED",
                user_id=user.id,
                resource_id=document.id,
            )

            db.delete(document)
            db.commit()

        except Exception:
            db.rollback()

            raise HTTPException(
                status_code=503,
                detail="Deletion incomplete; retry operation",
            )

    return {"status": "DELETED"}

@router.get("/{document_id}/permissions")
def list_permissions(
    document_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("ADMIN")),
):
    managed_document(db, admin, document_id)

    rows = db.execute(
        select(DocumentPermission, User)
        .join(
            User,
            DocumentPermission.user_id == User.id,
        )
        .where(
            DocumentPermission.document_id == document_id
        )
    ).all()

    return [
        {
            "user_id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "department": user.department,
        }
        for permission, user in rows
    ]
    
@router.get("/{document_id}/download")
def download_document(
    document_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    lock=Depends(get_pipeline_lock),
):
    with lock:
        if not can_read_document(
            db, user, document_id
        ):
            raise HTTPException(
                status_code=404,
                detail="Document not found",
            )

        document = db.get(Document, document_id)

        path = Path(document.source_path)

        if not path.is_file():
            raise HTTPException(
                status_code=404,
                detail="File not available",
            )

        log_event(
            db,
            "DOCUMENT_DOWNLOADED",
            user_id=user.id,
            resource_id=document.id,
        )

        db.commit()

        return FileResponse(
            path,
            filename=document.filename,
            media_type="application/octet-stream",
        )