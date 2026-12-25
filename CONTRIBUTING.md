# Contributing to KubeSentry

Thanks for helping make Kubernetes troubleshooting safer and faster.

## Ground rules

1. **Read-only, always.** KubeSentry must never create, update, patch or
   delete cluster resources. Pull requests that add mutating API calls will
   not be merged.
2. **Least privilege.** New checks should work with `get`/`list` permissions
   and degrade gracefully when access is restricted.
3. **No secrets in issues or tests.** Sanitise pod names, namespaces, image
   names and messages before sharing examples.
4. **Tests for new checks.** Every new diagnostic rule needs unit tests with
   fake pod objects — no live cluster required.

## Development setup

```bash
git clone https://github.com/MahadevMetre/kubesentry.git
cd kubesentry
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

## Making a change

1. Open an issue first for anything larger than a small fix, so we can agree
   on the approach.
2. Create a branch from `main`, e.g. `feat/node-checks` or
   `fix/oom-detection`.
3. Keep changes focused; update the README/CHANGELOG when behaviour changes.
4. Run `pytest -q` and make sure CI is green.
5. Open a pull request describing the problem, the change and how you tested
   it.

## Reporting bugs

Use the bug report template and include: KubeSentry version, Python version,
Kubernetes version, the exact command you ran, and sanitised output. A fake
pod object or JSON fixture that reproduces the issue is ideal.

## Suggesting features

Use the feature request template. Describe the production problem first, then
the check or output that would have helped. Real failure stories are the most
valuable input this project can get.

## Code of conduct

Be kind and constructive. See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
