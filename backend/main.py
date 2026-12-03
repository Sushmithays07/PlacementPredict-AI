from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.db.database import init_db
from backend.api.routes import router
from backend.config import ROOT
app=FastAPI(title="PlacementPredict AI",version="1.0.0",description="Student placement readiness platform")
app.add_middleware(CORSMiddleware,allow_origins=["http://127.0.0.1:5500","http://localhost:5500","null"],allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
app.include_router(router,prefix="/api")
@app.on_event("startup")
def startup(): init_db()
@app.get("/")
def root(): return {"product":"PlacementPredict AI","status":"running","docs":"/docs","api":"/api"}
