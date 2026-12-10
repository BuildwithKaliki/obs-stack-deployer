# obs-stack-deployer

**Prometheus + Grafana + Loki + Alertmanager for a whole fleet, from one registry.**
A Helmfile-based observability stack deployer driven by a cluster registry — add a cluster as a
JSON entry, get the full monitoring stack plus ServiceMonitors, alert routing and Grafana folders.
Built from the pattern I run at work, where one repo monitors 10+ EKS cluster families across
3 regions.

```
registry/clusters.json ──▶ scripts/render.py ──▶ helmfile --selector ...
   ┌────────────────┐                              │
   │ cluster: web-prod                             ▼
   │ region: eu-west-1              stacks/prometheus   stacks/grafana
   │ releases: [prometheus, ...]    stacks/loki         stacks/alertmanager
   └────────────────┘              + per-tool ServiceMonitors
```

## What you get per cluster

- **Prometheus** (kube-prometheus-stack) with retention and resource sizing per environment tier
- **Grafana** with dashboards-as-code, folder per platform tool
- **Loki** log aggregation (single-binary dev / distributed prod values)
- **Alertmanager** routing: platform alerts → platform on-call, app alerts → team webhook
- **ServiceMonitors** for tools that need them beyond default discovery (ArgoCD, Airflow, ...)

## Usage

```bash
# render the registry into per-cluster helmfile values
./scripts/render.py registry/clusters.json out/

# deploy the whole stack to one cluster
helmfile -f out/web-prod apply

# ...or select by label
helmfile -f out/ -l env=prod apply

# CI mode: plan only, print the diff
helmfile -f out/web-prod diff
```

## Registry format

```json
{
  "clusters": [
    {
      "name": "web-prod",
      "region": "eu-west-1",
      "env": "prod",
      "tier": "prod",
      "releases": ["prometheus", "grafana", "loki", "alertmanager"],
      "extra_service_monitors": ["argocd", "airflow"],
      "alert_channel": "#platform-oncall"
    }
  ]
}
```

Every field drives a decision: `tier` picks retention/scaling values, `env` picks namespaces and
`, `extra_service_monitors` adds tool monitors, `alert_channel` wires Alertmanager routing.

## Why

Monitoring installed per-cluster by hand becomes 10 slightly-different Prometheuses fast. A
registry plus one values structure keeps the fleet uniform: adding a cluster is a data change, not
a copy-paste-and-hope exercise.

```mermaid
flowchart TD
    R["clusters.json<br/>(fleet registry)"] --> P["render.py"]
    P --> H1["out/web-prod/helmfile.yaml"]
    P --> H2["out/web-uat/helmfile.yaml"]
    P --> H3["out/api-prod/helmfile.yaml"]
    H1 & H2 & H3 --> HF["helmfile apply<br/>(per cluster / -l selector)"]
    HF --> K1["kube-prometheus-stack"]
    HF --> K2["grafana + dashboards"]
    HF --> K3["loki"]
    HF --> K4["alertmanager<br/>→ #platform-oncall"]
    H1 & H2 & H3 --> SM["ServiceMonitors<br/>(argocd, airflow, ...)"]
```

## CI

Every push renders the demo registry and validates the output formats in GitHub Actions — see the
[Actions tab](../../actions). No cluster needed: the render stage is pure file generation, so CI
stays free and green.

## License

MIT
