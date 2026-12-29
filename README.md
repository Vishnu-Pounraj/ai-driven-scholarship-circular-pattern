# ScholarPulse — AI-Driven Scholarship Circular Parser & Automated Eligibility Verification System

A lightweight full-stack web application that parses scholarship circulars (PDF, web URL, or pasted text) using the **Groq API** (with a built-in rule-based fallback parser), stores structured schemes in **MySQL**, evaluates student profiles deterministically (`Eligible`, `Partially Eligible`, `Not Eligible`) with exact reasons, and provides interactive document checklists and deadline reminders.

## Stack

- **Backend**: FastAPI + SQLAlchemy 2.x + PyMySQL + `pypdf` + `beautifulsoup4` + `httpx` (calls Groq API directly) + PyJWT
- **Database**: MySQL 8+ (DDL provided in `backend/schema.sql`)
- **Frontend**: React 19 + Vite with normal HTML and plain CSS (no Tailwind / heavy UI frameworks)

---

## Project Structure

```text
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entrypoint, CORS, DB init & seed
│   │   ├── config.py            # Environment settings
│   │   ├── database.py          # MySQL SQLAlchemy engine/session
│   │   ├── models.py            # ORM tables (users, profiles, circulars, scholarships, rules, docs...)
│   │   ├── schemas.py           # Pydantic request/response & extraction schemas
│   │   ├── security.py          # PBKDF2 password hashing & JWT auth
│   │   ├── serializers.py       # Scholarship + evaluation serializers
│   │   ├── routers/             # auth, profile, circulars, scholarships, applications, notifications, admin
│   │   └── services/
│   │       ├── parser.py        # pypdf + BeautifulSoup4 extractor
│   │       ├── extractor.py     # Groq API JSON extractor + normalizers + fallback parser
│   │       ├── eligibility.py   # Deterministic rule engine & explainer
│   │       ├── notifications.py # Deadline reminder generator
│   │       └── seed.py          # Initial demo data
│   ├── tests/
│   │   └── test_core.py         # Unit tests
│   ├── schema.sql               # MySQL schema DDL
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── api.js
│   │   ├── utils.js
│   │   ├── styles.css           # Plain hand-crafted CSS
│   │   └── components/          # Auth, Dashboard cards, Modal, Profile, Upload, Tracker, Alerts, Admin
│   ├── index.html
│   ├── vite.config.js
│   └── package.json
└── sample_circulars/
    └── sample_scholarship_circular.txt
```

---

## Setup & Run Instructions

### 1. MySQL Setup (Automatic via `pymysql` or `mysql.connector`)
Start your MySQL server and update `backend/.env` with your credentials. Both drivers are supported:

- **PyMySQL (default)**: `DATABASE_URL=mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/scholarship_db`
- **mysql.connector**: `DATABASE_URL=mysql+mysqlconnector://root:YOUR_PASSWORD@localhost:3306/scholarship_db`

FastAPI automatically creates `scholarship_db` and all tables on startup via `pymysql` or `mysql.connector`. You can also initialize it manually with:
```powershell
cd backend
.\.venv\Scripts\python.exe setup_mysql.py
```
Or import the SQL DDL directly:
```sql
mysql -u root -p < backend/schema.sql
```

### 2. Configure & Start the Backend (FastAPI + Groq)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Edit `backend/.env`:
```env
DATABASE_URL=mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/scholarship_db
GROQ_API_KEY=gsk_your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
JWT_SECRET=replace-with-a-random-long-secret
```

> **Tip**: Even without `GROQ_API_KEY`, the backend automatically runs a lightweight rule-based NLP fallback extractor so you can test PDF/text parsing immediately. Add your Groq key to switch to full AI extraction.

Start the FastAPI server:
```powershell
uvicorn app.main:app --reload --port 8000
```
API docs are available at `http://localhost:8000/docs`.

### 3. Start the Frontend (React + Vite + Plain CSS)

Open a second terminal:
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

---

## Demo Accounts (auto-seeded when MySQL connects)

- **Student**: `student@scholarpulse.local` / `student123`
- **Admin**: `admin@scholarpulse.local` / `admin123`

You can test circular parsing right away by pasting the contents of `sample_circulars/sample_scholarship_circular.txt` into the **Parse Circular → Paste Circular Text** tab!

---

## Running Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
