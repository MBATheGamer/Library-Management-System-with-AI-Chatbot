# 📚 Bibliotheca — Library Management System

A full-featured Library Management System built with **FastAPI**, **SQLite**, and an **AI chatbot powered by Gemini Flash**.

## Features

- **Books CRUD** — Add, edit, delete, search, and filter books by genre
- **Members CRUD** — Manage library members with membership types
- **Borrow System** — Borrow and return books, track due dates, detect overdue
- **Dashboard** — Live stats: total books, members, active borrows, overdue alerts
- **AI Chatbot (Libby)** — Powered by Gemini Flash with real-time library data context

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Set your Gemini API Key

Get a free API key from [Google AI Studio](https://aistudio.google.com/app/apikey).

**Linux/macOS:**
```bash
export GEMINI_API_KEY="your_key_here"
```

**Windows:**
```cmd
set GEMINI_API_KEY=your_key_here
```

Or create a `.env` file and load it manually.

### 3. Run the server

```bash
uvicorn main:app --reload --port 8000
```

### 4. Open in browser

Visit: **http://localhost:8000**

## API Endpoints

### Books
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/books` | List all books (supports `?search=` and `?genre=`) |
| GET | `/api/books/{id}` | Get a book |
| POST | `/api/books` | Create a book |
| PUT | `/api/books/{id}` | Update a book |
| DELETE | `/api/books/{id}` | Delete a book |

### Members
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/members` | List all members (supports `?search=`) |
| GET | `/api/members/{id}` | Get a member |
| POST | `/api/members` | Create a member |
| PUT | `/api/members/{id}` | Update a member |
| DELETE | `/api/members/{id}` | Delete a member |

### Borrows
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/borrows` | List borrows (supports `?active_only=true`) |
| POST | `/api/borrows` | Borrow a book |
| PUT | `/api/borrows/{id}/return` | Return a book |
| DELETE | `/api/borrows/{id}` | Delete a borrow record |

### Other
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/stats` | Dashboard statistics |
| GET | `/api/genres` | List all genres |
| POST | `/api/chat` | AI chatbot (requires GEMINI_API_KEY) |

## Interactive API Docs

FastAPI auto-generates docs at: **http://localhost:8000/docs**

## Tech Stack

- **Backend**: FastAPI + Uvicorn
- **Database**: SQLite via SQLAlchemy ORM
- **AI**: Google Gemini 1.5 Flash
- **Frontend**: Vanilla JS + CSS (single-page app served by FastAPI)
