FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PORT=8080 DATA_DIR=/srv/data
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY data ./data
RUN useradd -m app && chown -R app /srv
USER app
CMD exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT}
