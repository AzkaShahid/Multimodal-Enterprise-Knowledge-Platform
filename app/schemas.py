
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


Role = Literal[
    "ADMIN",
    "MANAGER",
    "EMPLOYEE",
]

Visibility = Literal[
    "PRIVATE",
    "DEPARTMENT",
    "COMPANY",
]

Department = Literal[
    "HR",
    "Finance",
    "IT",
    "Legal",
    "Operations",
    "Sales",
    "General",
]


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(
        min_length=2, max_length=150
    )
    password: str = Field(
        min_length=12, max_length=128
    )
    role: Role = "EMPLOYEE"
    department: Department = "General"


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    department: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class ConversationCreate(BaseModel):
    title: str = Field(
        default="New conversation",
        min_length=1,
        max_length=255,
    )


class ChatRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=4000,
    )
    retrieval_mode: Literal[
        "semantic",
        "hybrid",
        "reranked",
    ] | None = None

    top_k: int = Field(default=8, ge=1, le=12)


class PermissionRequest(BaseModel):
    user_id: str


class DocumentAccessUpdate(BaseModel):
    visibility: Visibility
    department: Department
