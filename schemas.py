from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime


# Book Schemas
class BookBase(BaseModel):
    title: str
    author: str
    isbn: str
    genre: Optional[str] = None
    year: Optional[int] = None
    total_copies: int = 1
    description: Optional[str] = None


class BookCreate(BookBase):
    pass


class BookUpdate(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    genre: Optional[str] = None
    year: Optional[int] = None
    total_copies: Optional[int] = None
    description: Optional[str] = None


class BookResponse(BookBase):
    id: int
    available_copies: int
    created_at: datetime

    class Config:
        from_attributes = True


# Member Schemas
class MemberBase(BaseModel):
    name: str
    email: str
    phone: Optional[str] = None
    membership_type: str = "standard"


class MemberCreate(MemberBase):
    pass


class MemberUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    membership_type: Optional[str] = None
    is_active: Optional[bool] = None


class MemberResponse(MemberBase):
    id: int
    is_active: bool
    joined_at: datetime

    class Config:
        from_attributes = True


# Borrow Schemas
class BorrowCreate(BaseModel):
    book_id: int
    member_id: int
    due_date: datetime
    notes: Optional[str] = None


class BorrowResponse(BaseModel):
    id: int
    book_id: int
    member_id: int
    borrowed_at: datetime
    due_date: datetime
    returned_at: Optional[datetime] = None
    is_returned: bool
    notes: Optional[str] = None
    book: Optional[BookResponse] = None
    member: Optional[MemberResponse] = None

    class Config:
        from_attributes = True


# Chat Schema
class ChatMessage(BaseModel):
    message: str
    history: Optional[list] = []
