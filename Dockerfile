FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
RUN --mount=type=cache,target=/root/.cache/pip pip install hatchling && \
    python -c "import subprocess,sys,tomllib; deps=tomllib.load(open('pyproject.toml','rb'))['project']['dependencies']; subprocess.check_call([sys.executable,'-m','pip','install',*deps])"
COPY README.md ./
COPY src ./src
RUN pip install --no-cache-dir --no-deps --no-build-isolation .
COPY config ./config
COPY .streamlit ./.streamlit
COPY migrations ./migrations
COPY alembic.ini ./
ENV PYTHONUNBUFFERED=1 TZ=Asia/Ho_Chi_Minh
ENV STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
CMD ["python", "-m", "bc02.cli", "schedule"]
