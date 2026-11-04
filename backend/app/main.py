
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.database import engine, Base
from backend.app import models
from backend.app.routes import (
    users,
    shipments,
    forecast,
    optimization,
    risk,
    dashboard,
)

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="FreightIQ API",
    description="Intelligent Freight Forecasting and Vessel Charter Optimization",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router)
app.include_router(shipments.router)
app.include_router(forecast.router)
app.include_router(optimization.router)
app.include_router(risk.router)
app.include_router(dashboard.router)


@app.get("/")
def home():
    return {
        "message": "Welcome to FreightIQ API",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "database": "configured",
    }
