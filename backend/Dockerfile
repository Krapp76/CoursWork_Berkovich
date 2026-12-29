FROM python:3.12-slim AS builder
ARG INSTALL_ML=false
ENV VIRTUAL_ENV=/opt/venv
RUN python -m venv "$VIRTUAL_ENV"
ENV PATH="$VIRTUAL_ENV/bin:$PATH"
COPY requirements.txt requirements-ml.txt /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements.txt && if [ "$INSTALL_ML" = "true" ]; then pip install --no-cache-dir -r /tmp/requirements-ml.txt; fi
FROM python:3.12-slim AS runtime
ENV PATH="/opt/venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
COPY . .
RUN useradd --create-home app && chown -R app:app /app
USER app
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
