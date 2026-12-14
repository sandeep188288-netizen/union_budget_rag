"""FastAPI application entrypoint for Union Budget 2026-27 RAG."""

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router

load_dotenv()

app = FastAPI(
    title="Indian Union Budget 2026-27 RAG API",
    version="0.1.0",
    description="Modular FastAPI backend wrapping the LangGraph + ChromaDB Budget RAG workflow.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")
