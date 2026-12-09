# CENG413 — Requirements, Sprint & Test Tracking System

This is a web application for **Project Management and Test Tracking**. We built it for the **CENG413 Term Project (Fall 2026)** and deployed it on **VibeHub**.

The app brings **Project Managers (PM)**, **Business Analysts (BA)**, and **QA Analysts** together on one platform. It tracks the full workflow from start to finish:
**Project → Epic → Sprint → Requirement → Test Case & Steps → Test Result**.

* **Live App:** https://ceng413-220212014.okan-uni.atptech.services
* **Course:** CENG413 — Software Engineering / CI/CD & DevSecOps (Okan University, Fall 2026)

---

## 1. Roles and Workflow

Users can switch their role (`PM`, `BA`, or `QA`) from the top bar (`POST /set-role`). They can also change the language between **Turkish (`TR`)** and **English (`EN`)** (`POST /set-lang`).

| Role | Main Tasks in the App |
| :--- | :--- |
| **Project Manager (PM)** | Creates projects, adds main epics, opens sprints, and manages the plan. |
| **Business Analyst (BA)** | Writes functional requirements under epics and sets priorities. |
| **QA Analyst (QA)** | Creates test cases, adds ordered test steps, runs tests, and saves results. |

---

## 2. Main Features

1. **Dashboard (`/`)**: Shows live numbers for projects, epics, sprints, requirements, test cases, and test results.
2. **Projects (`/projects`)**: Lets you create and view software projects.
3. **Epics (`/epics`)**: Groups big features under a project.
4. **Sprints (`/sprints`)**: Helps you plan short work cycles (sprints).
5. **Requirements (`/requirements`)**: Stores functional requirements linked to projects, epics, and sprints.
6. **Test Cases & Steps (`/test-cases`)**: Links test cases to requirements and lists ordered test steps (`1, 2, 3...`).
7. **Test Results (`/test-results`)**: Saves test run outcomes (`Passed`, `Failed`, `Blocked`) with notes and dates.
8. **Traceability (`/traceability`)**: Shows the full chain in one table: `Project → Epic → Sprint → Requirement → Test Case → Latest Result`.
9. **System Status (`/status`, `/healthz`, `/readyz`)**: Checks if the app and database are healthy without showing secret keys.

---

## 3. Technology Stack & Rules

We kept the project simple, safe, and stateless to follow the CENG413 course rules:

* **Backend:** Python 3.12+, FastAPI, Uvicorn
* **Database:** PostgreSQL with safe SQL queries (`psycopg` v3). The app container does not store local data; all data stays in the VibeHub database.
* **Frontend:** Jinja2 HTML templates, a clean dark theme (`app/static/css/main.css`), and a **WebGL2 `GradientASCII`** animated background (`app/static/js/gradient-ascii.js`). If a browser does not support WebGL2 or reduces motion, it switches to a simple static background.
* **Docker & Security:** Multi-stage `Dockerfile` with a fixed base image, non-root user, environment variables (`DATABASE_URL`), `pytest` tests, and VibeHub security checks.

---

## 4. How to Run Locally

### What You Need
* **Python 3.12+**
* **PostgreSQL (Optional):** You can pass a `DATABASE_URL`. If you do not set it, all pages still open (`HTTP 200`) in read-only mode, and save actions safely return `HTTP 503`.

### Setup Steps

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

**macOS / Linux:**
```bash
python3 -m venv .venv
./.venv/bin/python -m pip install --upgrade pip
./.venv/bin/python -m pip install -r requirements.txt -r requirements-dev.txt
./.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Then open `http://127.0.0.1:8000` in your browser.

### Environment Variables

| Name | Required | Purpose |
| :--- | :--- | :--- |
| `DATABASE_URL` | Yes (for saving data) | PostgreSQL connection address (set safely in VibeHub). |
| `APP_ENV` | No | Environment name (for example: `local` or `production`). |

---

## 5. How to Run Tests

Run the automated tests with `pytest`:

```bash
# Windows
.\.venv\Scripts\python.exe -m pytest -v

# macOS / Linux
./.venv/bin/python -m pytest -v
```

All **18 tests** check that:
* `/healthz` and `/readyz` return healthy responses.
* All 9 pages open cleanly (`HTTP 200`) even without a database, and write requests safely return `HTTP 503`.
* `/status` never leaks database passwords or secrets.
* Role switching (`PM` / `BA` / `QA`) and language switching (`TR` / `EN`) save cookies safely and block bad redirects.
* Static CSS and JavaScript files load correctly.

---

## 6. Project Folders

```text
├── app/
│   ├── main.py                 # Starts FastAPI, static files, and role/language routes
│   ├── config.py               # Reads environment settings
│   ├── db.py                   # Creates tables and runs safe SQL queries
│   ├── i18n.py                 # Stores Turkish and English UI texts
│   ├── routers/                # Handles routes for all 9 pages
│   ├── static/
│   │   ├── css/                # Dark theme and background styles
│   │   └── js/                 # WebGL2 GradientASCII animation script
│   └── templates/              # Base layout (left menu + top bar) and 9 HTML pages
├── docs/                       # Project notes, features, and rules
├── tests/                      # Automated pytest files
├── Dockerfile                  # Secure production container setup
├── PRODUCT.md                  # Product overview
├── requirements.txt            # Main Python packages
└── requirements-dev.txt        # Test Python packages
```

---

## 7. AI Use Log (Course Requirement)

We followed the CENG413 rules for using AI: we never shared secret keys, we checked every line of code ourselves, and all code passed the same CI/CD security checks.

1. **Tools We Used:** We used AI coding assistants (LLM / VibeHub workspace agent) to help write FastAPI routes, SQL queries, `pytest` tests, the JavaScript WebGL2 background, and Turkish/English translations.
2. **How We Checked the Code:** Team members read all generated files, tested them locally with `pytest`, and checked them against `docs/INVARIANTS.md` before pushing to `main`.
3. **Mistakes We Found and Fixed:**
   * **Shader Regex Bug:** In the WebGL2 background script, the AI wrote `replace(/[0]$/, '')` instead of `replace(/\[0\]$/, '')`. This broke array uniform names like `uRamp[0]`. We fixed the regex and tested the static files with `pytest`.
   * **Security Image Updates:** The container scanner found outdated OS packages (`libc6` / `libc-bin`). We updated `Dockerfile` to upgrade system packages and ran the VibeHub security scan again before deploying.