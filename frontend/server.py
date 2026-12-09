"""Optional launcher: runs your existing FastAPI app unchanged and
(1) enables CORS so a separate frontend origin can call it,
(2) serves this frontend folder at http://127.0.0.1:8000/ui/

Run from the project root:  uvicorn frontend.server:app --reload
main.py is NOT modified."""

from pathlib import Path

from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from main import app  # your existing backend, untouched

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # fine for local development only
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/ui", StaticFiles(directory=Path(__file__).parent, html=True), name="ui")
