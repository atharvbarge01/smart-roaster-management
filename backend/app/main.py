from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.analytics_api import router as analytics_router
from app.api.crud import router as crud_router
from app.api.export_api import router as export_router
from app.api.roster_api import router as roster_router
from app.config import settings
from app.database import Base, SessionLocal, engine
from app.services.seed import seed_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="RosterIQ – Smart Workforce & Roster Management API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "RosterIQ API"}


app.include_router(crud_router, prefix="/api", tags=["Core Entities"])
app.include_router(roster_router, prefix="/api", tags=["Roster & Scheduling"])
app.include_router(analytics_router, prefix="/api", tags=["Dashboard & Analytics"])
app.include_router(export_router, prefix="/api", tags=["Exports"])

