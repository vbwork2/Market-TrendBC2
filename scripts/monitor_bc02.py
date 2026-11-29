"""Sample BC02 health from Windows without starting any application jobs."""

import argparse
import json
import subprocess
from datetime import datetime
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from typing import Any, cast

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "monitor"
SERVICES = ("dashboard", "postgres", "pipeline", "bge-m3")
HEALTH_PATHS = {"dashboard": "/_stcore/health", "bge-m3": "/health"}
JOB_STATUS_SQL = """
SET statement_timeout = '5s';
BEGIN READ ONLY;
SELECT json_build_object(
    'collection', (
        SELECT json_build_object('started_at', started_at, 'status', status)
        FROM crawl_runs
        WHERE NOT fixture
          AND status IN ('running', 'collected', 'empty', 'partial', 'failed', 'interrupted')
        ORDER BY started_at DESC LIMIT 1
    ),
    'processing', (
        SELECT json_build_object('started_at', started_at, 'status', status)
        FROM crawl_runs
        WHERE NOT fixture AND status IN ('processing', 'published', 'held', 'processing_failed')
          AND COALESCE(metrics ->> 'backfill', 'false') = 'false'
        ORDER BY started_at DESC LIMIT 1
    ),
    'delivery', (
        SELECT json_build_object('week', week, 'status', status, 'transport', transport)
        FROM report_deliveries WHERE NOT fixture
        ORDER BY week DESC, created_at DESC LIMIT 1
    )
);
COMMIT;
"""


def docker_output(docker: str, *args: str) -> str:
    return subprocess.run(
        [docker, *args],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        encoding="utf-8",
        check=True,
        timeout=15,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ).stdout.strip()


def docker_rows(output: str) -> list[dict[str, Any]]:
    # Compose versions return either an array or one JSON object per line.
    if output.startswith("["):
        return cast(list[dict[str, Any]], json.loads(output))
    return [json.loads(line) for line in output.splitlines()]


def http_health(port: int, path: str) -> int | str:
    connection = HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        connection.request("GET", path)
        return connection.getresponse().status
    except (OSError, HTTPException):
        return "unreachable"
    finally:
        connection.close()


def sample(docker: str) -> dict[str, Any]:
    now = datetime.now().astimezone()
    snapshot: dict[str, Any] = {"checked_at": now.isoformat(timespec="seconds")}
    try:
        containers = docker_rows(
            docker_output(docker, "compose", "ps", "--all", "--format", "json")
        )
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        return {**snapshot, "docker": "unavailable", "error_type": type(error).__name__}

    snapshot["docker"] = "available"
    services: dict[str, Any] = {name: {"state": "missing"} for name in SERVICES}
    snapshot["services"] = services
    running = {}
    for container in containers:
        name = container["Service"]
        labels = (container["Labels"] or "").lower().split(",")
        if name not in services or "com.docker.compose.oneoff=true" in labels:
            continue
        service = {"state": container["State"], "health": container["Health"] or None}
        services[name] = service
        if service["state"] == "running":
            running[container["Name"]] = service
            if name in HEALTH_PATHS:
                port = next(
                    (
                        port["PublishedPort"]
                        for port in (container["Publishers"] or [])
                        if port["URL"] == "127.0.0.1"
                        and port["Protocol"] == "tcp"
                        and port["PublishedPort"]
                    ),
                    None,
                )
                service["http"] = http_health(port, HEALTH_PATHS[name]) if port else "no_local_port"

    if running:
        try:
            stats = docker_output(
                docker, "stats", "--no-stream", "--format", "{{json .}}", *running
            )
            for row in docker_rows(stats):
                running[row["Name"]].update(cpu=row["CPUPerc"], memory=row["MemUsage"])
        except (OSError, subprocess.SubprocessError, ValueError):
            snapshot["resource_stats"] = "unavailable"

    if services["postgres"]["state"] == "running":
        try:
            jobs = json.loads(
                docker_output(
                    docker,
                    "compose",
                    "exec",
                    "-T",
                    "postgres",
                    "psql",
                    "-XAtq",
                    "-v",
                    "ON_ERROR_STOP=1",
                    "-U",
                    "bc02",
                    "-d",
                    "bc02",
                    "-c",
                    JOB_STATUS_SQL,
                )
            )
            for key in ("collection", "processing"):
                if jobs[key]:
                    started = datetime.fromisoformat(jobs[key]["started_at"])
                    jobs[key]["age_minutes"] = int((now - started).total_seconds() / 60)
            snapshot["jobs"] = jobs
        except (OSError, subprocess.SubprocessError, ValueError) as error:
            snapshot["jobs"] = {"status": "unavailable", "error_type": type(error).__name__}
    return snapshot


def record(snapshot: dict[str, Any]) -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    day = snapshot["checked_at"][:10]
    with (OUTPUT / f"{day}.jsonl").open("a", encoding="utf-8") as history:
        history.write(json.dumps(snapshot) + "\n")
    pending = OUTPUT / "latest.tmp"
    pending.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
    pending.replace(OUTPUT / "latest.json")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docker", default="docker.exe")
    parser.add_argument("--record", action="store_true", help="Write local status and history.")
    args = parser.parse_args()
    snapshot = sample(args.docker)
    if args.record:
        record(snapshot)
    else:
        print(json.dumps(snapshot, indent=2))


if __name__ == "__main__":
    main()
