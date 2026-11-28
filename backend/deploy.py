"""Serve API and built frontend on a single origin for hosted deployments."""
import os
from pathlib import Path
from fastapi.staticfiles import StaticFiles

# Render provides PostgreSQL URLs without SQLAlchemy's psycopg driver suffix.
url = os.environ.get('DATABASE_URL', '')
for prefix in ('postgresql://', 'postgres://'):
    if url.startswith(prefix):
        os.environ['DATABASE_URL'] = 'postgresql+psycopg://' + url[len(prefix):]
        break
from app.main import app

# Mount only after API routes so API endpoints have priority.
app.mount('/', StaticFiles(directory=Path(__file__).parent / 'dist', html=True), name='frontend')
