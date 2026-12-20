FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml ./
RUN python -m pip install --no-cache-dir .

COPY src/ ./src/
RUN if [ -d src/Models ] && [ ! -d src/models ]; then mv src/Models src/models; fi

CMD ["python", "-m", "uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
