FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt pyproject.toml ./
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src
COPY scripts/ ./scripts
RUN pip install -e .
CMD ["python", "scripts/pipeline.py"]