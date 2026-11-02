FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .
COPY config ./config
COPY migrations ./migrations
COPY alembic.ini ./
ENV PYTHONUNBUFFERED=1 TZ=Asia/Ho_Chi_Minh
CMD ["python", "-m", "bc02.cli", "schedule"]
