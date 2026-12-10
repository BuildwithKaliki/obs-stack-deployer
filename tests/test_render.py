"""Render tests — reuse the venv's pytest; pure file generation, no cluster needed."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).parent.parent
REGISTRY = REPO / "registry" / "clusters.json"


@pytest.fixture(scope="module")
def rendered(tmp_path_factory):
    out = tmp_path_factory.mktemp("rendered")
    proc = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "render.py"), str(REGISTRY), str(out)],
        capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stderr
    return out


def test_all_clusters_rendered(rendered):
    names = {d.name for d in rendered.iterdir() if d.is_dir()}
    reg = json.loads(REGISTRY.read_text())
    assert names == {c["name"] for c in reg["clusters"]}


def test_prod_tier_gets_higher_retention(rendered):
    values = json.loads((rendered / "web-prod" / "values.yaml").read_text())
    assert values["prometheus"]["retention"] == "30d"
    assert values["prometheus"]["replicas"] == 2
    assert values["loki"]["mode"] == "distributed"


def test_nonprod_tier_lean_defaults(rendered):
    values = json.loads((rendered / "web-uat" / "values.yaml").read_text())
    assert values["prometheus"]["retention"] == "7d"
    assert values["prometheus"]["replicas"] == 1


def test_loki_only_when_requested(rendered):
    with_loki = json.loads((rendered / "web-prod" / "values.yaml").read_text())
    without = json.loads((rendered / "web-uat" / "values.yaml").read_text())
    assert "loki" in with_loki
    assert "loki" not in without


def test_service_monitors_per_cluster(rendered):
    api_prod = list((rendered / "api-prod" / "servicemonitors").glob("*_servicemonitor.yaml"))
    assert {f.name.split("_")[0] for f in api_prod} == {"argocd", "airflow", "longhorn"}

    sandbox = list((rendered / "sandbox" / "servicemonitors").glob("*.yaml"))
    assert sandbox == []  # cluster requested none


def test_helmfile_references_only_requested_releases(rendered):
    hf = (rendered / "sandbox" / "helmfile.yaml").read_text()
    assert "kube-prometheus-stack" in hf
    assert "loki" not in hf


def test_alert_routing_passed_through(rendered):
    values = json.loads((rendered / "sandbox" / "values.yaml").read_text())
    assert values["alertmanager"]["route_to"] == "#dev-notify"
