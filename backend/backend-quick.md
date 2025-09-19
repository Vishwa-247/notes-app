# Backend - Quick Start (Notes App)

This quick README helps you run the backend locally (fast), run unit tests, and deploy with AWS SAM when ready.

Paths:
- Lambda handler: `backend/src_backend/notes_handler.py`
- Tests: `backend/tests/unit/`
- SAM template: `backend/infra/template.yaml`
- Requirements: `backend/requirements.txt`
- Mock API (fast local): `mock-server.js` (repo root or backend root)

---

# 1. Quick goals
- Fast local dev: run tests with moto (no AWS required).
- Frontend integration: use `mock-server.js` to serve API endpoints the frontend expects (`/api/notes`).
- Deploy: use SAM when AWS CLI, SAM and Docker are available.

---

# 2. Prerequisites (local)
- Python 3.11 (recommended) and pip
- Node.js + npm (for mock server if you use it)
- Git
- (For SAM deployments) Docker, AWS CLI v2, AWS SAM CLI

---

# 3. Install Python deps (local)
Open terminal in `backend/`:

Windows PowerShell:
```powershell
cd backend
python -m venv .venv
. .venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
