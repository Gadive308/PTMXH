"""Production entry point for the existing API and the built React application."""
import os

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .api import app
from .storage import ROOT

DIST = ROOT / "frontend/dist"


@app.get("/_launcher", include_in_schema=False)
def instance():
    return {"instance": os.environ.get("VNBIZGRAPH_INSTANCE")}


@app.get("/", include_in_schema=False)
@app.get("/chat", include_in_schema=False)
@app.get("/analytics", include_in_schema=False)
@app.get("/explorer", include_in_schema=False)
def index():
    return FileResponse(DIST / "index.html")


app.mount("/", StaticFiles(directory=DIST), name="frontend")
