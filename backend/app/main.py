"""
UP Integrated Surface & Groundwater Resource Assessment System
=====================================================================
Main FastAPI application entry point.

Title (fixed per project decision):
"Integrated Assessment of Surface Water and Groundwater Resources for
Evaluating Regional Net Water Requirement and Water Availability Using
Remote Sensing, GIS, and Hydrological Analysis"

Study Area: Uttar Pradesh, India (75 districts)
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os

from app.routers import endpoints

app = FastAPI(
    title="UP Integrated Water Resource Assessment System",
    description=(
        "Integrated Assessment of Surface Water and Groundwater Resources for "
        "Evaluating Regional Net Water Requirement and Water Availability Using "
        "Remote Sensing, GIS, and Hydrological Analysis -- Study Area: Uttar Pradesh"
    ),
    version="1.0.0",
)

# CORS: allow the Netlify-hosted frontend (and local dev) to call this API.
# Set FRONTEND_URL env var on Render to your actual Netlify domain once deployed.
frontend_url = os.environ.get("FRONTEND_URL", "*")
allowed_origins = [frontend_url] if frontend_url != "*" else ["*"]
# Always allow localhost for local development regardless of production setting
if frontend_url != "*":
    allowed_origins.extend([
        "http://localhost:3000", "http://localhost:5500", "http://127.0.0.1:5500",
        "http://localhost:8000",
    ])

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(endpoints.router)


@app.get("/")
def root():
    return {
        "project": "UP Integrated Water Resource Assessment System",
        "status": "online",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health():
    return {"status": "ok"}
