FROM python:3.12-slim
WORKDIR /app

# Mirror the repo layout: server.py resolves the UI as ../frontend relative to its
# own file, so frontend/ must stay a SIBLING of the backend directory. Flattening
# backend/* into /app breaks that -- STATIC resolves to /frontend and every static
# request 404s while the JSON API keeps working, which is easy to miss.
COPY backend/requirements.txt backend/
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/server.py backend/db.py backend/insights.py backend/
COPY frontend/ ./frontend

ENV DATA_DIR=/data PYTHONUNBUFFERED=1
EXPOSE 8000
# Running the script puts /app/backend on sys.path, so `import db` still resolves.
CMD ["python", "backend/server.py"]
