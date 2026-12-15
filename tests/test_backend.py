
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)
from app.db.session import Base
from app.db.models import (
    User,
    Document,
    DocumentPermission,
    Conversation,
    AuditLog,
)
from app.api.dependencies import (
    get_current_user,
    require_roles,
)
from app.services.permissions import (
    get_allowed_document_ids,
    can_read_document,
    can_manage_document,
)
from app.services.audit_service import log_event
from app.api.routes.conversations import (
    owned_conversation,
)
from app.retrieval.secure_search import secure_retrieve
from app.services.rag_service import (
    answer_authorized_question,
)


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(engine)

    with Session(engine) as session:
        yield session

    engine.dispose()


@pytest.fixture
def users(db):
    result = {}

    for name, role, department in [
        ("admin", "ADMIN", "IT"),
        ("manager", "MANAGER", "Finance"),
        ("finance", "EMPLOYEE", "Finance"),
        ("hr", "EMPLOYEE", "HR"),
    ]:
        user = User(
            email=f"{name}@example.com",
            full_name=name,
            password_hash="unused-in-permission-tests",
            role=role,
            department=department,
        )

        db.add(user)
        result[name] = user

    db.commit()

    return result


@pytest.fixture
def documents(db, users):
    result = {}

    definitions = [
        ("company", "COMPANY", "HR", "READY"),
        ("finance", "DEPARTMENT", "Finance", "READY"),
        ("hr", "DEPARTMENT", "HR", "READY"),
        ("private", "PRIVATE", "Finance", "READY"),
        ("failed", "COMPANY", "IT", "FAILED"),
        ("processing", "COMPANY", "IT", "PROCESSING"),
    ]

    for name, visibility, department, status in definitions:
        document = Document(
            content_hash=name,
            filename=f"{name}.txt",
            source_path=f"test/{name}.txt",
            file_type="txt",
            file_size=100,
            owner_id=users["manager"].id,
            department=department,
            visibility=visibility,
            status=status,
        )

        db.add(document)
        result[name] = document

    db.commit()

    return result


# Authentication tests


def test_password_is_hashed():
    password = "test-password-123"
    hashed = hash_password(password)

    assert hashed != password


def test_correct_password():
    hashed = hash_password("test-password-123")

    assert verify_password(
        "test-password-123", hashed
    )


def test_wrong_password():
    hashed = hash_password("test-password-123")

    assert not verify_password("wrong", hashed)


def test_jwt_subject():
    token = create_access_token("user-123")

    assert decode_access_token(token)["sub"] == "user-123"


def test_expired_jwt():
    now = datetime.now(timezone.utc)

    token = jwt.encode(
        {
            "sub": "user-123",
            "iat": now - timedelta(hours=2),
            "exp": now - timedelta(hours=1),
            "type": "access",
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_invalid_signature():
    token = jwt.encode(
        {"sub": "user-123"},
        "incorrect-secret-key-for-testing-123",
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token)


def test_inactive_user_rejected(db, users):
    user = users["finance"]
    user.is_active = False
    db.commit()

    token = create_access_token(user.id)

    with pytest.raises(HTTPException) as error:
        get_current_user(token=token, db=db)

    assert error.value.status_code == 401


def test_role_required(users):
    dependency = require_roles("ADMIN")

    with pytest.raises(HTTPException) as error:
        dependency(user=users["finance"])

    assert error.value.status_code == 403


def test_admin_role_accepted(users):
    dependency = require_roles("ADMIN")

    assert dependency(
        user=users["admin"]
    ).role == "ADMIN"


# Document authorization tests


def test_admin_can_read_ready_documents(
    db, users, documents
):
    allowed = get_allowed_document_ids(
        db, users["admin"]
    )

    assert len(allowed) == 4


def test_finance_department_access(
    db, users, documents
):
    allowed = get_allowed_document_ids(
        db, users["finance"]
    )

    assert allowed == {
        documents["company"].id,
        documents["finance"].id,
    }


def test_hr_department_access(
    db, users, documents
):
    allowed = get_allowed_document_ids(
        db, users["hr"]
    )

    assert allowed == {
        documents["company"].id,
        documents["hr"].id,
    }


def test_private_document_denied(
    db, users, documents
):
    assert not can_read_document(
        db,
        users["finance"],
        documents["private"].id,
    )


def test_owner_can_read_private_document(
    db, users, documents
):
    assert can_read_document(
        db,
        users["manager"],
        documents["private"].id,
    )


def test_failed_document_excluded(
    db, users, documents
):
    assert not can_read_document(
        db,
        users["admin"],
        documents["failed"].id,
    )


def test_processing_document_excluded(
    db, users, documents
):
    assert not can_read_document(
        db,
        users["admin"],
        documents["processing"].id,
    )


def test_explicit_document_permission(
    db, users, documents
):
    db.add(
        DocumentPermission(
            document_id=documents["private"].id,
            user_id=users["hr"].id,
        )
    )

    db.commit()

    assert can_read_document(
        db,
        users["hr"],
        documents["private"].id,
    )


def test_revoked_permission(
    db, users, documents
):
    permission = DocumentPermission(
        document_id=documents["private"].id,
        user_id=users["hr"].id,
    )

    db.add(permission)
    db.commit()

    db.delete(permission)
    db.commit()

    assert not can_read_document(
        db,
        users["hr"],
        documents["private"].id,
    )


def test_ml_department_not_authoritative(
    db, users, documents
):
    document = documents["hr"]
    document.predicted_department = "Finance"
    db.commit()

    assert not can_read_document(
        db,
        users["finance"],
        document.id,
    )


def test_manager_can_manage_owned_document(
    users, documents
):
    assert can_manage_document(
        users["manager"],
        documents["private"],
    )


def test_employee_cannot_manage_document(
    users, documents
):
    assert not can_manage_document(
        users["finance"],
        documents["finance"],
    )


def test_admin_can_manage_document(
    users, documents
):
    assert can_manage_document(
        users["admin"],
        documents["private"],
    )


# Conversation isolation tests


def test_conversation_owner(db, users):
    conversation = Conversation(
        user_id=users["finance"].id,
        title="Finance chat",
    )

    db.add(conversation)
    db.commit()

    result = owned_conversation(
        db,
        users["finance"],
        conversation.id,
    )

    assert result.id == conversation.id


def test_other_user_conversation_denied(db, users):
    conversation = Conversation(
        user_id=users["finance"].id,
        title="Finance chat",
    )

    db.add(conversation)
    db.commit()

    with pytest.raises(HTTPException) as error:
        owned_conversation(
            db,
            users["hr"],
            conversation.id,
        )

    assert error.value.status_code == 404


# Audit logging tests


def test_audit_event_saved(db, users):
    event = log_event(
        db,
        "TEST_EVENT",
        user_id=users["admin"].id,
        details={"status": "success"},
    )

    db.commit()

    assert db.get(AuditLog, event.id).action == "TEST_EVENT"


# Secure retrieval tests


def test_empty_permissions_skip_retrieval():
    result = secure_retrieve(
        query="Confidential information",
        store=None,
        allowed_document_ids=set(),
    )

    assert result == []


def test_dense_receives_authorized_ids(monkeypatch):
    captured = {}

    def fake_search(query, **kwargs):
        captured.update(kwargs)
        return []

    monkeypatch.setattr(
        "app.retrieval.secure_search.semantic_search",
        fake_search,
    )

    secure_retrieve(
        query="Finance policy",
        store=None,
        allowed_document_ids={"allowed-1"},
        mode="semantic",
    )

    assert captured["allowed_document_ids"] == {
        "allowed-1"
    }


def test_unauthorized_dense_result_removed(monkeypatch):
    monkeypatch.setattr(
        "app.retrieval.secure_search.semantic_search",
        lambda *args, **kwargs: [
            {"document_id": "restricted"}
        ],
    )

    result = secure_retrieve(
        query="Confidential information",
        store=None,
        allowed_document_ids={"allowed"},
        mode="semantic",
    )

    assert result == []


def test_unauthorized_lexical_chunks_removed(
    monkeypatch
):
    captured = []

    class FakeStore:
        def get_document_chunks(self, ids):
            return [
                {
                    "document_id": "allowed",
                    "text": "Company handbook",
                },
                {
                    "document_id": "restricted",
                    "text": "Private payroll",
                },
            ]

    class FakeBM25:
        def __init__(self, chunks):
            captured.extend(chunks)

        def search(self, query, top_k):
            return []

    monkeypatch.setattr(
        "app.retrieval.secure_search.semantic_search",
        lambda *args, **kwargs: [],
    )

    monkeypatch.setattr(
        "app.retrieval.secure_search.BM25Search",
        FakeBM25,
    )

    secure_retrieve(
        query="Payroll",
        store=FakeStore(),
        allowed_document_ids={"allowed"},
        mode="hybrid",
    )

    assert len(captured) == 1
    assert captured[0]["document_id"] == "allowed"


def test_rag_fails_closed_on_unauthorized_result(
    db, users, documents, monkeypatch
):
    monkeypatch.setattr(
        "app.services.rag_service.secure_retrieve",
        lambda **kwargs: [
            {
                "document_id": documents["private"].id
            }
        ],
    )

    def forbidden_generation(*args, **kwargs):
        pytest.fail("LLM must not receive restricted data")

    monkeypatch.setattr(
        "app.services.rag_service.generate_answer",
        forbidden_generation,
    )

    with pytest.raises(
        RuntimeError,
        match="Unauthorized retrieval",
    ):
        answer_authorized_question(
            db=db,
            user=users["hr"],
            store=None,
            question="Show private information",
        )
