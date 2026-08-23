import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.config import settings
from app.repositories.provider import data_source_label
from app.api import scenarios, plans, vendors, objections, audit, auth, dashboard

app = FastAPI(
    title="VendoX API",
    description="VendoX — AI-Assisted Civic Scenario & Fair Vending Allocation Platform Backend API",
    version="1.0.0"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Router Registrations
app.include_router(auth.router)
app.include_router(scenarios.router)
app.include_router(plans.router)
app.include_router(vendors.router)
app.include_router(objections.router)
app.include_router(audit.router)
app.include_router(dashboard.router)

# Mount static files directory
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
def serve_index():
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "VendoX Backend API is running"}

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "app_env": settings.APP_ENV,
        "solver": "OR-Tools MILP",
        "ai_parser": "Anthropic/Heuristic Fallback",
        "data_source": data_source_label(),
        "auth": "enabled"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
