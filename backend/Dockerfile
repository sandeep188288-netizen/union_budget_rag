FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements-deploy.txt .

RUN pip install --upgrade pip && \
    pip install -r requirements-deploy.txt

COPY . .

# Pre-build persistent ChromaDB index from validated chunks.jsonl (657 vectors) using ONNX BGE.
RUN python -m src.vectorstore.chroma_store --rebuild

EXPOSE 8000

CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
