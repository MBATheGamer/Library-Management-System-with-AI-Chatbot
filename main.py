from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from sqlalchemy import or_
from datetime import datetime
from typing import List, Optional
from google import genai
from google.genai import types as genai_types
import os
import json
import time
import random

from database import get_db, init_db, Book, Member, Borrow
from schemas import (
    BookCreate, BookUpdate, BookResponse,
    MemberCreate, MemberUpdate, MemberResponse,
    BorrowCreate, BorrowResponse, ChatMessage,
)

# ─── Lifespan (replaces deprecated @app.on_event) ────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Library Management System", version="1.0.0", lifespan=lifespan)

# Configure Gemini
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# ─── Frontend ────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def index():
    # Serve index.html from the same directory as main.py
    html_path = os.path.join(os.path.dirname(__file__), "index.html")
    try:
        with open(html_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse(content="<h1>index.html not found</h1>", status_code=404)


# ─── Books CRUD ──────────────────────────────────────────────────────────────

@app.get("/api/books", response_model=List[BookResponse])
def get_books(search: Optional[str] = None, genre: Optional[str] = None,
              db: Session = Depends(get_db)):
    query = db.query(Book)
    if search:
        query = query.filter(
            or_(Book.title.ilike(f"%{search}%"), Book.author.ilike(f"%{search}%"),
                Book.isbn.ilike(f"%{search}%"))
        )
    if genre:
        query = query.filter(Book.genre == genre)
    return query.all()


@app.get("/api/books/{book_id}", response_model=BookResponse)
def get_book(book_id: int, db: Session = Depends(get_db)):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


@app.post("/api/books", response_model=BookResponse, status_code=201)
def create_book(book: BookCreate, db: Session = Depends(get_db)):
    existing = db.query(Book).filter(Book.isbn == book.isbn).first()
    if existing:
        raise HTTPException(status_code=400, detail="ISBN already exists")
    db_book = Book(**book.model_dump(), available_copies=book.total_copies)
    db.add(db_book)
    db.commit()
    db.refresh(db_book)
    return db_book


@app.put("/api/books/{book_id}", response_model=BookResponse)
def update_book(book_id: int, book: BookUpdate, db: Session = Depends(get_db)):
    db_book = db.query(Book).filter(Book.id == book_id).first()
    if not db_book:
        raise HTTPException(status_code=404, detail="Book not found")
    update_data = book.model_dump(exclude_unset=True)
    if "total_copies" in update_data:
        diff = update_data["total_copies"] - db_book.total_copies
        db_book.available_copies = max(0, db_book.available_copies + diff)
    for key, value in update_data.items():
        setattr(db_book, key, value)
    db.commit()
    db.refresh(db_book)
    return db_book


@app.delete("/api/books/{book_id}")
def delete_book(book_id: int, db: Session = Depends(get_db)):
    db_book = db.query(Book).filter(Book.id == book_id).first()
    if not db_book:
        raise HTTPException(status_code=404, detail="Book not found")
    active_borrows = db.query(Borrow).filter(
        Borrow.book_id == book_id, Borrow.is_returned == False
    ).count()
    if active_borrows > 0:
        raise HTTPException(status_code=400, detail="Cannot delete book with active borrows")
    db.delete(db_book)
    db.commit()
    return {"message": "Book deleted successfully"}


# ─── Members CRUD ────────────────────────────────────────────────────────────

@app.get("/api/members", response_model=List[MemberResponse])
def get_members(search: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(Member)
    if search:
        query = query.filter(
            or_(Member.name.ilike(f"%{search}%"), Member.email.ilike(f"%{search}%"))
        )
    return query.all()


@app.get("/api/members/{member_id}", response_model=MemberResponse)
def get_member(member_id: int, db: Session = Depends(get_db)):
    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return member


@app.post("/api/members", response_model=MemberResponse, status_code=201)
def create_member(member: MemberCreate, db: Session = Depends(get_db)):
    existing = db.query(Member).filter(Member.email == member.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    db_member = Member(**member.model_dump())
    db.add(db_member)
    db.commit()
    db.refresh(db_member)
    return db_member


@app.put("/api/members/{member_id}", response_model=MemberResponse)
def update_member(member_id: int, member: MemberUpdate, db: Session = Depends(get_db)):
    db_member = db.query(Member).filter(Member.id == member_id).first()
    if not db_member:
        raise HTTPException(status_code=404, detail="Member not found")
    for key, value in member.model_dump(exclude_unset=True).items():
        setattr(db_member, key, value)
    db.commit()
    db.refresh(db_member)
    return db_member


@app.delete("/api/members/{member_id}")
def delete_member(member_id: int, db: Session = Depends(get_db)):
    db_member = db.query(Member).filter(Member.id == member_id).first()
    if not db_member:
        raise HTTPException(status_code=404, detail="Member not found")
    active_borrows = db.query(Borrow).filter(
        Borrow.member_id == member_id, Borrow.is_returned == False
    ).count()
    if active_borrows > 0:
        raise HTTPException(status_code=400, detail="Member has unreturned books")
    db.delete(db_member)
    db.commit()
    return {"message": "Member deleted successfully"}


# ─── Borrows ─────────────────────────────────────────────────────────────────

@app.get("/api/borrows", response_model=List[BorrowResponse])
def get_borrows(active_only: bool = False, db: Session = Depends(get_db)):
    query = db.query(Borrow)
    if active_only:
        query = query.filter(Borrow.is_returned == False)
    return query.order_by(Borrow.borrowed_at.desc()).all()


@app.post("/api/borrows", response_model=BorrowResponse, status_code=201)
def borrow_book(borrow: BorrowCreate, db: Session = Depends(get_db)):
    book = db.query(Book).filter(Book.id == borrow.book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    if book.available_copies < 1:
        raise HTTPException(status_code=400, detail="No copies available")
    member = db.query(Member).filter(Member.id == borrow.member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    if not member.is_active:
        raise HTTPException(status_code=400, detail="Member account is inactive")
    db_borrow = Borrow(**borrow.model_dump())
    book.available_copies -= 1
    db.add(db_borrow)
    db.commit()
    db.refresh(db_borrow)
    return db_borrow


@app.put("/api/borrows/{borrow_id}/return", response_model=BorrowResponse)
def return_book(borrow_id: int, db: Session = Depends(get_db)):
    db_borrow = db.query(Borrow).filter(Borrow.id == borrow_id).first()
    if not db_borrow:
        raise HTTPException(status_code=404, detail="Borrow record not found")
    if db_borrow.is_returned:
        raise HTTPException(status_code=400, detail="Book already returned")
    db_borrow.is_returned = True
    db_borrow.returned_at = datetime.utcnow()
    db_borrow.book.available_copies += 1
    db.commit()
    db.refresh(db_borrow)
    return db_borrow


@app.delete("/api/borrows/{borrow_id}")
def delete_borrow(borrow_id: int, db: Session = Depends(get_db)):
    db_borrow = db.query(Borrow).filter(Borrow.id == borrow_id).first()
    if not db_borrow:
        raise HTTPException(status_code=404, detail="Borrow record not found")
    if not db_borrow.is_returned:
        db_borrow.book.available_copies += 1
    db.delete(db_borrow)
    db.commit()
    return {"message": "Borrow record deleted"}


# ─── Stats ───────────────────────────────────────────────────────────────────

@app.get("/api/stats")
def get_stats(db: Session = Depends(get_db)):
    total_books = db.query(Book).count()
    total_members = db.query(Member).filter(Member.is_active == True).count()
    active_borrows = db.query(Borrow).filter(Borrow.is_returned == False).count()
    overdue = db.query(Borrow).filter(
        Borrow.is_returned == False,
        Borrow.due_date < datetime.utcnow()
    ).count()
    return {
        "total_books": total_books,
        "total_members": total_members,
        "active_borrows": active_borrows,
        "overdue_books": overdue,
    }


# ─── AI Chatbot ──────────────────────────────────────────────────────────────

@app.post("/api/chat")
async def chat(msg: ChatMessage, db: Session = Depends(get_db)):
    if not GEMINI_API_KEY:
        raise HTTPException(
            status_code=400,
            detail="GEMINI_API_KEY not configured. Set it as an environment variable.",
        )

    books = db.query(Book).all()
    members = db.query(Member).filter(Member.is_active == True).all()
    active_borrows = db.query(Borrow).filter(Borrow.is_returned == False).all()

    books_info = [{"id": b.id, "title": b.title, "author": b.author,
                   "genre": b.genre, "available": b.available_copies,
                   "total": b.total_copies} for b in books]
    members_info = [{"id": m.id, "name": m.name, "email": m.email,
                     "type": m.membership_type} for m in members]
    borrows_info = [{"id": br.id, "book": br.book.title, "member": br.member.name,
                     "due": br.due_date.isoformat(),
                     "overdue": br.due_date < datetime.utcnow()}
                    for br in active_borrows]

    system_context = f"""You are Libby, an intelligent assistant for a Library Management System.
You have access to the current library data:

BOOKS ({len(books_info)} total):
{json.dumps(books_info, indent=2)}

ACTIVE MEMBERS ({len(members_info)} total):
{json.dumps(members_info, indent=2)}

ACTIVE BORROWS ({len(borrows_info)} total):
{json.dumps(borrows_info, indent=2)}

Help users with:
- Finding books by title, author, or genre
- Checking book availability
- Member information and borrow history
- Overdue book alerts
- Library statistics and recommendations
- General library management questions

Be friendly, concise, and helpful. Format responses with markdown when useful."""

    client = genai.Client(api_key=GEMINI_API_KEY)

    history = []
    for h in (msg.history or []):
        if h.get("role") in ("user", "model"):
            history.append(
                genai_types.Content(
                    role=h["role"],
                    parts=[genai_types.Part(text=h["content"])],
                )
            )

    contents = history + [
        genai_types.Content(
            role="user",
            parts=[genai_types.Part(text=msg.message)],
        )
    ]
    config = genai_types.GenerateContentConfig(system_instruction=system_context)

    # Retry up to 3 times on 503 overload errors, with exponential back-off
    max_retries = 3
    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=contents,
                config=config,
            )
            return {"response": response.text}

        except Exception as e:
            err = str(e)
            is_overloaded = "503" in err or "UNAVAILABLE" in err or "high demand" in err.lower()
            is_last_attempt = attempt == max_retries - 1

            if is_overloaded and not is_last_attempt:
                # Exponential back-off: 2s, 4s, 8s  +  small random jitter
                wait = (2 ** (attempt + 1)) + random.uniform(0, 1)
                time.sleep(wait)
                continue  # retry

            # Non-retryable error, or retries exhausted
            status = 503 if is_overloaded else 500
            detail = (
                "Gemini is experiencing high demand. Please try again in a moment."
                if is_overloaded
                else f"AI error: {err}"
            )
            raise HTTPException(status_code=status, detail=detail)


# ─── Genres ──────────────────────────────────────────────────────────────────

@app.get("/api/genres")
def get_genres(db: Session = Depends(get_db)):
    genres = db.query(Book.genre).distinct().filter(Book.genre.isnot(None)).all()
    return [g[0] for g in genres]
