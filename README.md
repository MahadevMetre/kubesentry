# KubeSentry

Read-only Kubernetes diagnostics CLI that detects `CrashLoopBackOff`, `OOMKilled`, image pull errors, and high restart counts without requiring cluster-admin permissions.

## Install

```bash
pip install -e ".[dev]"