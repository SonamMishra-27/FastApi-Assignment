"""Pydantic v2 request and response models."""
from datetime import datetime
from enum import Enum
from typing import Annotated, List, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)


# --------------------------------------------------------------------------- enums
class TicketCategory(str, Enum):
    TECHNICAL = "Technical"
    BILLING = "Billing"
    GENERAL = "General"


class TicketPriority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class TicketStatus(str, Enum):
    OPEN = "Open"
    IN_PROGRESS = "In Progress"
    RESOLVED = "Resolved"
    CLOSED = "Closed"


# Trimmed, non-empty strings (whitespace-only values are rejected too)
NameStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
TitleStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
DescriptionStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]


class StrictRequest(BaseModel):
    """Base for all request bodies: unknown fields (e.g. role, user_id) are rejected."""

    model_config = ConfigDict(extra="forbid")


# --------------------------------------------------------------------- 5.1 / 5.2 auth
class UserRegister(StrictRequest):
    name: NameStr
    email: EmailStr
    password: str = Field(min_length=8, max_length=72, description="Minimum 8 characters")

    @field_validator("email")
    @classmethod
    def normalise_email(cls, value: str) -> str:
        return value.lower()


class LoginRequest(StrictRequest):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)

    @field_validator("email")
    @classmethod
    def normalise_email(cls, value: str) -> str:
        return value.lower()


# ------------------------------------------------------------------- 5.3 - 5.5 tickets
class TicketCreate(StrictRequest):
    """user_id is NOT accepted: ownership comes from the authenticated session."""

    title: TitleStr
    description: DescriptionStr
    category: TicketCategory
    priority: TicketPriority


class TicketUpdate(StrictRequest):
    """PUT - complete update: every editable field is required."""

    title: TitleStr
    description: DescriptionStr
    category: TicketCategory
    priority: TicketPriority


class _PartialModel(StrictRequest):
    """Shared checks for PATCH models: at least one field, and no explicit nulls."""

    @model_validator(mode="after")
    def at_least_one_field(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        nulls = sorted(f for f in self.model_fields_set if getattr(self, f) is None)
        if nulls:
            raise ValueError(f"Field(s) cannot be null: {', '.join(nulls)}")
        return self


class TicketPatch(_PartialModel):
    """PATCH - send only the field(s) being changed; everything else is preserved."""

    title: Optional[TitleStr] = None
    description: Optional[DescriptionStr] = None
    category: Optional[TicketCategory] = None
    priority: Optional[TicketPriority] = None


class AdminTicketPatch(_PartialModel):
    """Administrator PATCH - status and/or priority only."""

    status: Optional[TicketStatus] = None
    priority: Optional[TicketPriority] = None


# ----------------------------------------------------------------------- responses
class UserResponse(BaseModel):
    """Never contains the password or the password hash."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: str
    is_active: bool


class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    category: TicketCategory
    priority: TicketPriority
    status: TicketStatus
    user_id: int
    created_at: datetime
    updated_at: datetime


class AdminTicketResponse(TicketResponse):
    """Ticket plus the associated user information (administrator view)."""

    owner: UserResponse


class MessageResponse(BaseModel):
    message: str


class RegisterResponse(BaseModel):
    message: str
    user: UserResponse


class LoginResponse(BaseModel):
    message: str
    user: UserResponse


class DeleteResponse(BaseModel):
    message: str
    ticket_id: int


class DashboardResponse(BaseModel):
    welcome_message: str
    user_id: int
    user_name: str
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    closed_tickets: int
    recent_tickets: List[TicketResponse] = []


class AdminDashboardResponse(BaseModel):
    total_users: int
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    closed_tickets: int
