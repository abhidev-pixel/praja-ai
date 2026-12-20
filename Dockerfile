FROM python:3.12-slim

WORKDIR /app

# Install backend dependencies
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

# Pre-download the local embedding model so container startup is fast
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')"

# Copy backend code and cleaned legal dataset
COPY backend/ /app/backend/
COPY chunks/kerala_police_act_chunks_cleaned.jsonl /app/chunks/kerala_police_act_chunks_cleaned.jsonl

WORKDIR /app/backend

ENV APP_ENV=production
ENV CHROMA_DB_PATH=/app/backend/chroma_db
ENV PORT=7860

EXPOSE 7860

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]
