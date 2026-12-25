# Changelog

All notable changes to KubeSentry are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project aims to follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Full README with install, usage, RBAC and roadmap documentation
- Contributing guide, code of conduct and security policy
- GitHub Actions CI (Python 3.11–3.13) and Dependabot configuration
- Issue and pull-request templates
- Additional unit tests for image-pull, config-error, high-restart and
  healthy-pod cases
- Example JSON output under `examples/`
- Optional `--deployments` scans for replica shortfalls and stalled rollouts

## [0.1.0] - 2026-12-21

### Added

- Initial read-only pod diagnostics CLI (`kubesentry scan`)
- Detection for `CrashLoopBackOff`, `ImagePullBackOff`, `ErrImagePull`,
  `CreateContainerConfigError`, `OOMKilled` and high restart counts
- Table and JSON output, single-namespace and all-namespace scanning
- Read-only RBAC example in `deploy/readonly-rbac.yaml`
- Unit tests for CrashLoopBackOff and OOMKilled detection
