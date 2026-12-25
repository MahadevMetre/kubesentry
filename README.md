# KubeSentry

[![CI](https://github.com/MahadevMetre/kubesentry/actions/workflows/ci.yml/badge.svg)](https://github.com/MahadevMetre/kubesentry/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](pyproject.toml)

**Read-only Kubernetes workload diagnostics for teams who cannot — or should not — use cluster-admin access for everyday troubleshooting.**

KubeSentry scans pods and reports the failures operators look for first:
`CrashLoopBackOff`, `OOMKilled`, image-pull errors, container configuration
errors and containers with a high restart count. It can also check deployment
replica availability and rollout progress. It never creates, updates or
deletes anything in your cluster.

> **Status:** alpha (`v0.1.0`). The core pod checks work and are unit-tested;
> the CLI and output format may still change before `v1.0.0`. Feedback and
> real-world failure cases are very welcome.

## Why KubeSentry?

`kubectl get pods` tells you a pod is unhealthy. Finding *which* containers
need attention across a namespace — and why — usually means several more
commands and a lot of scanning. KubeSentry turns that into one read-only pass:

- **Safe by design** — only `get`/`list` style reads; no cluster modifications.
- **Least-privilege friendly** — ships a read-only RBAC example, so it can run
  without cluster-admin permissions.
- **Human and machine readable** — a Rich table for terminals, JSON for
  scripts and CI.
- **Focused** — one small CLI that does workload diagnostics well, instead of a
  dashboard you have to deploy and maintain.

## What it detects

| Finding | Severity | Meaning |
| --- | --- | --- |
| `CrashLoopBackOff` | CRITICAL | Container keeps crashing and restarting |
| `ImagePullBackOff` / `ErrImagePull` | CRITICAL | Image cannot be pulled |
| `CreateContainerConfigError` | CRITICAL | Container configuration is invalid |
| `OOMKilled` | CRITICAL | Container was killed for exceeding its memory limit |
| `HighRestarts` | WARNING | Container has restarted 3 or more times |
| `NoAvailableReplicas` | CRITICAL | Deployment requests replicas but none are available |
| `ReplicaShortfall` | WARNING | Deployment has some available replicas and fewer ready or available replicas than desired |
| `DeploymentRolloutStalled` | WARNING | Rollout stopped progressing or has made no progress within its configured deadline |

## Install

Requires Python 3.11+ and a kubeconfig with read access to pods (or in-cluster
credentials when running inside Kubernetes).

```bash
git clone https://github.com/MahadevMetre/kubesentry.git
cd kubesentry
pip install .
```

## Usage

```bash
# Scan the default namespace
kubesentry

# Scan one namespace
kubesentry --namespace production
kubesentry -n production

# Scan every namespace
kubesentry --all-namespaces
kubesentry -A

# JSON output for scripts / CI
kubesentry -A --output json
kubesentry -A -o json

# Include deployment availability and rollout checks
kubesentry --deployments -n production
```

Deployment findings include `name` and desired, ready and available replica
counts. Deployments scaled to zero are skipped. Rollout findings honor the
deployment's progress deadline (600 seconds by default) and skip paused rollouts.
If deployment listing is forbidden, the CLI reports that on stderr and still
returns pod findings.

Illustrative JSON output (see [`examples/sample-output.json`](examples/sample-output.json)):

```json
[
  {
    "severity": "CRITICAL",
    "namespace": "production",
    "pod": "payment-api-7d9c8f6b5-x2abc",
    "container": "app",
    "reason": "CrashLoopBackOff",
    "restarts": 7,
    "message": "back-off restarting failed container"
  }
]
```

When nothing is wrong, KubeSentry says so and exits without touching the
cluster.

## Read-only RBAC example

[`deploy/readonly-rbac.yaml`](deploy/readonly-rbac.yaml) creates a
`kubesentry-reader` ServiceAccount with `get`/`list` access to pods, nodes,
events, services, endpoints, deployments and replicasets.

Review it before applying — cluster-wide read access can still expose useful
metadata about your workloads, so scope it down to the namespaces you need if
your security policy requires it:

```bash
kubectl apply -f deploy/readonly-rbac.yaml
```

## Development

```bash
git clone https://github.com/MahadevMetre/kubesentry.git
cd kubesentry
pip install -e ".[dev]"
pytest -q
```

CI runs the test suite on Python 3.11, 3.12 and 3.13 for every push and pull
request to `main`.

## Roadmap

- [ ] Configurable restart threshold and severity rules
- [ ] Exit codes suitable for CI health gates
- [x] Deployment availability checks
- [ ] Node-level checks
- [ ] Event correlation for richer finding messages
- [ ] Published package and signed releases
- [ ] More output formats (CSV / SARIF) if users ask for them

Ideas and use cases are tracked in
[GitHub Issues](https://github.com/MahadevMetre/kubesentry/issues). If
KubeSentry misses a failure mode you hit in production, please open an issue
with a sanitised example.

## Contributing

Contributions are welcome — bug reports, documentation fixes, new diagnostic
checks and tests especially. Please read [CONTRIBUTING.md](CONTRIBUTING.md)
first. The one hard rule: **KubeSentry stays read-only.** Features that modify
cluster state are out of scope.

## Security

Please do not report vulnerabilities in public issues. See
[SECURITY.md](SECURITY.md) for how to report them privately.

## Licence

MIT — see [LICENSE](LICENSE).

## Maintainer

KubeSentry is maintained by [Mahadev Metre](https://github.com/MahadevMetre),
a DevOps engineer working on cloud and automation tooling.
