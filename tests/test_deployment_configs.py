"""Structural checks for Phase 12's deployment assets (Part B).

These don't spin up Docker or a real Redis/Prometheus/Grafana — they
verify the checked-in configuration files are valid YAML/Dockerfile
syntax and declare the services/behavior Part B requires, the same
"parse it, assert its shape" discipline used for the pipeline's own
declarative configuration.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

_REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_yaml(relative_path: str) -> dict[str, Any]:
    result: dict[str, Any] = yaml.safe_load(
        (_REPO_ROOT / relative_path).read_text(encoding="utf-8")
    )
    return result


def test_docker_compose_declares_every_required_service() -> None:
    """docker-compose.yml declares app, worker, redis, nginx, prometheus, and grafana."""
    compose = _load_yaml("docker-compose.yml")
    assert set(compose["services"]) == {"app", "worker", "redis", "nginx", "prometheus", "grafana"}


def test_docker_compose_app_has_a_healthcheck() -> None:
    """The app service defines a healthcheck (required for startup ordering to work)."""
    compose = _load_yaml("docker-compose.yml")
    assert "healthcheck" in compose["services"]["app"]


def test_docker_compose_worker_waits_for_app_and_redis_to_be_healthy() -> None:
    """The worker only starts once its dependencies report healthy (startup ordering)."""
    depends_on = _load_yaml("docker-compose.yml")["services"]["worker"]["depends_on"]
    assert depends_on["app"]["condition"] == "service_healthy"
    assert depends_on["redis"]["condition"] == "service_healthy"


def test_docker_compose_nginx_waits_for_a_healthy_app() -> None:
    """nginx only starts once the app is healthy."""
    depends_on = _load_yaml("docker-compose.yml")["services"]["nginx"]["depends_on"]
    assert depends_on["app"]["condition"] == "service_healthy"


def test_docker_compose_declares_persistent_volumes() -> None:
    """Every stateful service's data directory is backed by a named volume."""
    compose = _load_yaml("docker-compose.yml")
    assert set(compose["volumes"]) == {
        "veris-data",
        "veris-reports",
        "redis-data",
        "prometheus-data",
        "grafana-data",
    }


def test_docker_compose_services_restart_unless_stopped() -> None:
    """Every long-running service restarts automatically unless explicitly stopped."""
    compose = _load_yaml("docker-compose.yml")
    for name in ("app", "worker", "redis", "nginx", "prometheus", "grafana"):
        assert compose["services"][name]["restart"] == "unless-stopped"


def test_docker_compose_app_and_worker_have_a_graceful_shutdown_grace_period() -> None:
    """app/worker get extra time to finish in-flight work before being killed."""
    compose = _load_yaml("docker-compose.yml")
    assert compose["services"]["app"]["stop_grace_period"] == "30s"
    assert compose["services"]["worker"]["stop_grace_period"] == "30s"


def test_prometheus_config_scrapes_the_app_metrics_endpoint() -> None:
    """prometheus.yml scrapes the app's /metrics path."""
    config = _load_yaml("deploy/prometheus/prometheus.yml")
    job = config["scrape_configs"][0]
    assert job["metrics_path"] == "/metrics"
    assert job["static_configs"][0]["targets"] == ["app:8000"]


def test_grafana_datasource_points_at_prometheus() -> None:
    """Grafana's provisioned datasource targets the prometheus service."""
    datasource = _load_yaml("deploy/grafana/provisioning/datasources/prometheus.yml")
    assert datasource["datasources"][0]["url"] == "http://prometheus:9090"
    assert datasource["datasources"][0]["type"] == "prometheus"


def test_nginx_config_proxies_to_the_app_service() -> None:
    """nginx.conf's upstream points at the app service on port 8000."""
    config = (_REPO_ROOT / "deploy" / "nginx" / "nginx.conf").read_text(encoding="utf-8")
    assert "server app:8000;" in config


def test_dockerfile_declares_a_healthcheck_and_veris_serve_cmd() -> None:
    """The Dockerfile has a HEALTHCHECK and starts the real server, not a placeholder."""
    dockerfile = (_REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "HEALTHCHECK" in dockerfile
    assert 'CMD ["veris", "serve"' in dockerfile
    assert "EXPOSE 8000" in dockerfile


def test_dockerfile_accepts_git_sha_and_build_timestamp_build_args() -> None:
    """The Dockerfile accepts build args feeding `veris.release`'s env vars."""
    dockerfile = (_REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "ARG GIT_SHA" in dockerfile
    assert "ARG BUILD_TIMESTAMP" in dockerfile
    assert "VERIS_GIT_SHA=${GIT_SHA}" in dockerfile
    assert "VERIS_BUILD_TIMESTAMP=${BUILD_TIMESTAMP}" in dockerfile
