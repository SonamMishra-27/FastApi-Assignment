from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from enum import Enum

class TicketCategory(str, Enum):
    technical = "Technical"
    billing = "Billing"
    general = "General"

class TicketPriority(str, Enum):
    low = "Low"
    medium = "Medium"
    high = "High"

class TicketStatus(str, Enum):
    open = "Open"
    in_progress = "In Progress"
    resolved = "Resolved"
    closed = "Closed"

class RegisterRequest(BaseModel):
    name: str = Field(min_length=1)
    email: EmailStr
    password: str = Field(min_length=8)

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TicketCreate(BaseModel):
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    category: TicketCategory
    priority: TicketPriority

class TicketPut(BaseModel):
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    category: TicketCategory
    priority: TicketPriority

class TicketPatch(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1)
    description: Optional[str] = Field(default=None, min_length=1)
    category: Optional[TicketCategory] = None
    priority: Optional[TicketPriority] = None

class AdminTicketPatch(BaseModel):
    status: Optional[TicketStatus] = None
    priority: Optional[TicketPriority] = None

class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str
    category: str
    priority: str
    status: str
    user_id: int
    created_at: datetime
    updated_at: datetime

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: EmailStr
    role: str
    is_active: bool

class UserDashboardResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    user_id: int
    user_name: str
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    recent_tickets: list[TicketResponse]

class AdminDashboardResponse(BaseModel):
    total_users: int
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    closed_tickets: int

class AdminTicketResponse(TicketResponse):
    associated_user: UserResponse

class TicketCreateResponse(TicketResponse):
    pass
