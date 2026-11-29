FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
RUN --mount=type=cache,target=/root/.cache/pip pip install hatchling && \
    python -c "import subprocess,sys,tomllib; deps=tomllib.load(open('pyproject.toml','rb'))['project']['dependencies']; subprocess.check_call([sys.executable,'-m','pip','install',*deps])"
COPY README.md ./
COPY src ./src
COPY design-system ./design-system
RUN pip install --no-cache-dir --no-deps --no-build-isolation .
# Build with --build-arg INSTALL_BROWSER=true to crawl sources that set render_js: true.
ARG INSTALL_BROWSER=false
RUN if [ "$INSTALL_BROWSER" = "true" ]; then \
        apt-get update && apt-get install -y --no-install-recommends libatomic1 && \
        pip install --no-cache-dir "playwright>=1.48,<2" && \
        python -m playwright install --with-deps chromium && \
        rm -rf /var/lib/apt/lists/*; \
    fi
COPY config ./config
COPY .streamlit ./.streamlit
COPY migrations ./migrations
COPY alembic.ini ./
ENV PYTHONUNBUFFERED=1 TZ=Asia/Ho_Chi_Minh
ENV STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
CMD ["python", "-m", "bc02.cli", "schedule"]
