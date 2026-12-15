
from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.api.dependencies import (
    get_current_user,
    require_roles,
)
from app.db.models import (
    User,
    Conversation,
    Message,
    AuditLog,
)
from app.db.session import get_db
from app.services.permissions import (
    accessible_documents_query,
)


router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"],
)


@router.get("/overview")
def overview(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    documents = db.scalars(
        accessible_documents_query(user)
    ).all()

    conversations = db.scalar(
        select(func.count(Conversation.id)).where(
            Conversation.user_id == user.id
        )
    )

    messages = db.scalars(
        select(Message).join(
            Conversation,
            Message.conversation_id == Conversation.id,
        ).where(
            Conversation.user_id == user.id,
            Message.role == "assistant",
        )
    ).all()

    allowed_ids = {
        document.id for document in documents
    }

    visible_messages = [
        message for message in messages
        if set(
            (message.response_metadata or {}).get(
                "source_document_ids", []
            )
        ).issubset(allowed_ids)
    ]

    timings = [
        message.response_metadata["timing"][
            "total_seconds"
        ]
        for message in visible_messages
        if "timing" in message.response_metadata
    ]

    return {
        "total_documents": len(documents),
        "indexed_chunks": sum(
            item.chunk_count for item in documents
        ),
        "total_conversations": conversations,
        "total_ai_responses": len(visible_messages),
        "department_distribution": dict(
            Counter(
                item.department for item in documents
            )
        ),
        "file_type_distribution": dict(
            Counter(
                item.file_type for item in documents
            )
        ),
        "response_status_distribution": dict(
            Counter(
                item.response_metadata.get(
                    "status", "UNKNOWN"
                )
                for item in visible_messages
            )
        ),
        "average_response_seconds": (
            round(sum(timings) / len(timings), 3)
            if timings else 0
        ),
    }


@router.get("/audit-logs")
def audit_logs(
    limit: int = 50,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("ADMIN")),
):
    limit = max(1, min(limit, 200))

    logs = db.scalars(
        select(AuditLog).order_by(
            AuditLog.created_at.desc()
        ).limit(limit)
    ).all()

    return [
        {
            "id": log.id,
            "user_id": log.user_id,
            "action": log.action,
            "resource_id": log.resource_id,
            "details": log.details,
            "created_at": log.created_at,
        }
        for log in logs
    ]
