# Security Policy

## Supported versions

| Version | Supported |
| --- | --- |
| 0.1.x | ✅ |
| < 0.1 | ❌ |

## Reporting a vulnerability

Please do **not** open a public issue for security problems.

Use GitHub's private vulnerability reporting for this repository:
<https://github.com/MahadevMetre/kubesentry/security/advisories/new>

If that page is unavailable, contact the maintainer through their GitHub
profile (<https://github.com/MahadevMetre>) and ask for a private channel —
without including exploit details in the first message.

Please include:

- A description of the issue and its impact
- Steps to reproduce, with sanitised output
- Affected version and environment

You can expect an acknowledgement within a few days. Please give the
maintainer reasonable time to fix the issue before disclosing it publicly.

## Security design notes

- KubeSentry is read-only: it only lists/gets pod information and performs no
  cluster modifications.
- The example RBAC in `deploy/readonly-rbac.yaml` grants cluster-wide
  `get`/`list` on a small set of resources. Read access can still reveal
  workload metadata — review and scope it to your namespaces where possible.
- KubeSentry uses your existing kubeconfig or in-cluster credentials and does
  not store or transmit credentials anywhere.
