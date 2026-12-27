import json
from contextlib import asynccontextmanager
from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from fastapi.staticfiles import StaticFiles
import os

from app.db import (
    compute_file_hash,
    create_job,
    get_by_hash,
    get_by_id,
    init_db,
    list_invoices,
    mark_job_failed,
    update_job_result,
)
from app.normalizer import process_invoice

# Allowed file extensions and max file size (10 MB) for safety
ALLOWED_EXTENSIONS = (".pdf", ".png", ".jpg", ".jpeg")
MAX_FILE_BYTES = 10 * 1024 * 1024


# lifespan runs startup code ONCE when the web server boots up
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # Make sure invoices.db and its table exist before accepting requests
    yield      # Server runs here until stopped


app = FastAPI(
    title="Microsoft Foundry Invoice Intake API",
    description="Production pipeline: Document Intelligence (F0) -> Foundry Portal Agent -> Python Math",
    version="1.0.0",
    lifespan=lifespan,
)


# Read allowed frontend URLs from an environment variable (comma-separated).
# Locally it defaults to localhost:5173; on Azure we'll add your Static Web App URL!
raw_origins = os.environ.get("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
allowed_origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def _run_pipeline_in_background(job_id: int, file_bytes: bytes) -> None:
    """Runs safely in the background and saves either the result or the error to SQLite."""
    try:
        result = process_invoice(file_bytes)
        update_job_result(job_id, result)
    except Exception as exc:
        mark_job_failed(job_id, str(exc))


@app.get("/", include_in_schema=False)
def home():
    """Automatically redirect http://127.0.0.1:8000/ to the interactive /docs UI."""
    return RedirectResponse(url="/docs")


@app.get("/health")
def health_check():
    """Standard production endpoint so cloud hosts know the server is alive."""
    return {"status": "ok"}


@app.post("/invoices/upload", status_code=202)
async def upload_invoice(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    """Upload a PDF/image invoice. Duplicate files return the cached result immediately ($0)."""
    filename = (file.filename or "unknown").lower()
    if not filename.endswith(ALLOWED_EXTENSIONS):
        raise HTTPException(status_code=400, detail=f"Unsupported file type. Allowed: {ALLOWED_EXTENSIONS}")

    # 'await' lets FastAPI read the uploaded file bytes without blocking other users
    file_bytes = await file.read()
    if not file_bytes or len(file_bytes) > MAX_FILE_BYTES:
        raise HTTPException(status_code=400, detail="File is empty or exceeds 10 MB limit.")

    # Check SHA-256 fingerprint to prevent duplicate processing
    file_hash = compute_file_hash(file_bytes)
    existing = get_by_hash(file_hash)
    if existing:
        return {
            "duplicate": True,
            "job_id": existing["id"],
            "status": existing["status"],
            "message": "Duplicate file detected — returned saved result ($0 Azure cost!).",
        }

    # New file: create a 'queued' row in SQLite and process in the background
    job_id = create_job(file_hash=file_hash, filename=file.filename or "invoice.pdf")
    background_tasks.add_task(_run_pipeline_in_background, job_id, file_bytes)

    return {
        "duplicate": False,
        "job_id": job_id,
        "status": "queued",
        "check_result_url": f"/invoices/{job_id}",
    }


@app.get("/invoices")
def get_all_invoices(limit: int = 50):
    """List recent invoices from the audit database."""
    return {"items": list_invoices(limit=limit)}


@app.get("/invoices/{job_id}")
def get_invoice_status(job_id: int):
    """Fetch full details and extracted JSON for one invoice by its job_id."""
    row = get_by_id(job_id)
    if not row:
        raise HTTPException(status_code=404, detail=f"Invoice job {job_id} not found.")

    # Convert stored JSON text back into a clean JSON object for the API response
    if row.get("result_json"):
        row["result"] = json.loads(row.pop("result_json"))
    else:
        row.pop("result_json", None)
    return row

# Serve the built React frontend at "/" when frontend/dist exists (e.g., on Azure!)
frontend_dist = Path("frontend/dist")
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")