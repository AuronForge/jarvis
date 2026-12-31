FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml ./
COPY src ./src

RUN pip install --no-cache-dir .

EXPOSE 4304
CMD ["uvicorn", "productforge_engine.api.app:app", "--host", "0.0.0.0", "--port", "4304"]
