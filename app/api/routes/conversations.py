
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import (
    get_current_user,
    get_vector_store,
    get_pipeline_lock,
)
from app.core.config import settings
from app.db.models import Conversation, Message, User
from app.db.session import get_db
from app.schemas import ConversationCreate, ChatRequest
from app.services.permissions import (
    get_allowed_document_ids,
)
from app.services.rag_service import (
    answer_authorized_question,
)
from app.services.audit_service import log_event


router = APIRouter(
    prefix="/conversations",
    tags=["AI Conversations"],
)


def owned_conversation(db, user, conversation_id):
    conversation = db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user.id,
        )
    )

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    return conversation


@router.post("", status_code=201)
def create_conversation(
    payload: ConversationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    conversation = Conversation(
        user_id=user.id,
        title=payload.title,
    )

    db.add(conversation)
    db.commit()

    return {
        "id": conversation.id,
        "title": conversation.title,
        "created_at": conversation.created_at,
    }


@router.get("")
def list_conversations(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    conversations = db.scalars(
        select(Conversation).where(
            Conversation.user_id == user.id
        ).order_by(
            Conversation.created_at.desc()
        )
    ).all()

    return [
        {
            "id": item.id,
            "title": item.title,
            "created_at": item.created_at,
        }
        for item in conversations
    ]


@router.get("/{conversation_id}/messages")
def list_messages(
    conversation_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    lock=Depends(get_pipeline_lock),
):
    with lock:
        owned_conversation(
            db, user, conversation_id
        )

        allowed_ids = get_allowed_document_ids(
            db, user
        )

        messages = db.scalars(
            select(Message).where(
                Message.conversation_id
                == conversation_id
            ).order_by(Message.created_at)
        ).all()

        output = []

        for message in messages:
            metadata = message.response_metadata or {}

            source_ids = set(
                metadata.get("source_document_ids", [])
            )

            restricted = (
                message.role == "assistant"
                and not source_ids.issubset(allowed_ids)
            )

            output.append({
                "id": message.id,
                "role": message.role,
                "content": (
                    "This response is no longer accessible."
                    if restricted
                    else message.content
                ),
                "citations": (
                    [] if restricted
                    else message.citations
                ),
                "metadata": (
                    {} if restricted
                    else metadata
                ),
                "created_at": message.created_at,
            })

        return output


@router.post("/{conversation_id}/messages")
def ask_question(
    conversation_id: str,
    payload: ChatRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    store=Depends(get_vector_store),
    lock=Depends(get_pipeline_lock),
):
    with lock:
        conversation = owned_conversation(
            db, user, conversation_id
        )

        question = payload.question.strip()

        if not question:
            raise HTTPException(
                status_code=400,
                detail="Question cannot be empty",
            )

        mode = (
            payload.retrieval_mode
            or settings.rag_default_mode
        )

        try:
            result = answer_authorized_question(
                db=db,
                user=user,
                store=store,
                question=question,
                mode=mode,
                top_k=payload.top_k,
            )

        except RuntimeError:
            log_event(
                db,
                "RAG_REQUEST_FAILED",
                user_id=user.id,
                resource_id=conversation.id,
            )

            db.commit()

            raise HTTPException(
                status_code=503,
                detail="AI service unavailable",
            )

        user_message = Message(
            conversation_id=conversation.id,
            role="user",
            content=question,
        )

        source_document_ids = result["context_document_ids"]

        assistant_message = Message(
            conversation_id=conversation.id,
            role="assistant",
            content=result["answer"],
            citations=result["sources"],
            response_metadata={
                "status": result["status"],
                "model": result.get("model"),
                "retrieval_mode": mode,
                "timing": result["timing"],
                "source_document_ids": source_document_ids,
            },
        )

        db.add_all([
            user_message,
            assistant_message,
        ])

        log_event(
            db,
            "RAG_QUERY_COMPLETED",
            user_id=user.id,
            resource_id=conversation.id,
            details={
                "status": result["status"],
                "retrieval_mode": mode,
                "total_seconds": result["timing"][
                    "total_seconds"
                ],
            },
        )

        db.commit()

        return {
            "conversation_id": conversation.id,
            "message_id": assistant_message.id,
            **result,
        }


@router.delete("/{conversation_id}")
def delete_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    lock=Depends(get_pipeline_lock),
):
    with lock:
        conversation = owned_conversation(
            db, user, conversation_id
        )

        db.delete(conversation)

        log_event(
            db,
            "CONVERSATION_DELETED",
            user_id=user.id,
            resource_id=conversation_id,
        )

        db.commit()

    return {"status": "DELETED"}
