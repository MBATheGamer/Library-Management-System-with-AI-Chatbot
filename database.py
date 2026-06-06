from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime

DATABASE_URL = "sqlite:///./library.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Book(Base):
    __tablename__ = "books"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False, index=True)
    author = Column(String, nullable=False)
    isbn = Column(String, unique=True, nullable=False)
    genre = Column(String, nullable=True)
    year = Column(Integer, nullable=True)
    total_copies = Column(Integer, default=1)
    available_copies = Column(Integer, default=1)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    borrows = relationship("Borrow", back_populates="book")


class Member(Base):
    __tablename__ = "members"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    phone = Column(String, nullable=True)
    membership_type = Column(String, default="standard")
    is_active = Column(Boolean, default=True)
    joined_at = Column(DateTime, default=datetime.utcnow)

    borrows = relationship("Borrow", back_populates="member")


class Borrow(Base):
    __tablename__ = "borrows"

    id = Column(Integer, primary_key=True, index=True)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=False)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)
    borrowed_at = Column(DateTime, default=datetime.utcnow)
    due_date = Column(DateTime, nullable=False)
    returned_at = Column(DateTime, nullable=True)
    is_returned = Column(Boolean, default=False)
    notes = Column(Text, nullable=True)

    book = relationship("Book", back_populates="borrows")
    member = relationship("Member", back_populates="borrows")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    Base.metadata.create_all(bind=engine)
    # Seed some sample data
    db = SessionLocal()
    if db.query(Book).count() == 0:
        books = [
            Book(title="The Great Gatsby", author="F. Scott Fitzgerald", isbn="978-0-7432-7356-5",
                 genre="Fiction", year=1925, total_copies=3, available_copies=3,
                 description="A novel about the American dream set in the Jazz Age."),
            Book(title="To Kill a Mockingbird", author="Harper Lee", isbn="978-0-06-112008-4",
                 genre="Fiction", year=1960, total_copies=2, available_copies=2,
                 description="A story about racial injustice and childhood innocence in Alabama."),
            Book(title="1984", author="George Orwell", isbn="978-0-452-28423-4",
                 genre="Dystopian", year=1949, total_copies=4, available_copies=4,
                 description="A dystopian novel about a totalitarian surveillance state."),
            Book(title="Clean Code", author="Robert C. Martin", isbn="978-0-13-235088-4",
                 genre="Technology", year=2008, total_copies=2, available_copies=2,
                 description="A handbook of agile software craftsmanship."),
            Book(title="Dune", author="Frank Herbert", isbn="978-0-441-17271-9",
                 genre="Science Fiction", year=1965, total_copies=3, available_copies=3,
                 description="An epic science fiction saga about politics, religion, and ecology."),
        ]
        db.add_all(books)

        members = [
            Member(name="Alice Johnson", email="alice@library.com", phone="555-0101",
                   membership_type="premium"),
            Member(name="Bob Smith", email="bob@library.com", phone="555-0102",
                   membership_type="standard"),
        ]
        db.add_all(members)
        db.commit()
    db.close()
