# Microsoft Foundry Invoice Intake

Production invoice processing pipeline built with Microsoft Foundry, Document Intelligence (F0), FastAPI, SQLite, and React + TypeScript.

## Architecture
1. **Frontend (React + Vite + TypeScript):** Upload PDF/image invoices & view audit history.
2. **Backend (FastAPI + SQLite):** Prevents duplicate uploads (SHA-256) and verifies invoice math.
3. **Azure Document Intelligence (F0):** Extracts OCR text and table hints (500 pages/month free).
4. **Microsoft Foundry Portal (`invoice-normalizer-agent`):** Normalizes data using `gpt-4.1-mini`, Guardrails, Tracing, and Evaluations.

## How to Run Locally (2 Terminals in VS Code)

### Terminal 1 — Backend (Python FastAPI)
```powershell
.\.venv\Scripts\Activate.ps1
uvicorn app.api:app --reload
```
Backend runs at: http://127.0.0.1:8000

### Terminal 2 — Frontend (React + Vite)
```powershell
cd frontend
npm run dev
```
Website opens at: http://localhost:5173

## How to Run Automated Tests
```powershell
pytest -v
```