# Maintainer notes

KubeSentry is maintained by Mahadev Metre
([@MahadevMetre](https://github.com/MahadevMetre)).

## Maintenance principles

- **Read-only first.** No feature may create, update or delete cluster
  resources. Diagnostics only.
- **Least privilege.** Checks should work with `get`/`list` RBAC and fail
  clearly, not silently, when permissions are missing.
- **Small, tested rules.** Each diagnostic is a small, unit-tested rule with
  fake pod fixtures; no live cluster is needed to contribute.
- **Honest status.** The project is alpha. Usage, limitations and roadmap are
  documented in the README rather than oversold.

## Release checklist

1. Update `CHANGELOG.md` and the version in `pyproject.toml`.
2. Confirm CI is green on Python 3.11, 3.12 and 3.13.
3. Tag the release (`vX.Y.Z`) and publish GitHub release notes summarising
   user-visible changes.
4. Verify install from a clean environment:
   `pip install git+https://github.com/MahadevMetre/kubesentry.git@vX.Y.Z`

## Triage

- Bugs: reproduce with a fake fixture where possible, then fix with a test.
- Feature requests: prioritise real production failure modes over speculative
  checks.
- Security reports: handled privately per `SECURITY.md`.
