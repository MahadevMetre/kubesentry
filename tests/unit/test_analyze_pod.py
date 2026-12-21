from types import SimpleNamespace
from kubesentry.cli import analyze_pod


def _mock_pod(reason="CrashLoopBackOff", restarts=5, oom=False):
    waiting = SimpleNamespace(reason=reason, message="back-off restarting") if not oom else None
    terminated = SimpleNamespace(reason="OOMKilled") if oom else None
    status = SimpleNamespace(
        name="app",
        restart_count=restarts,
        state=SimpleNamespace(waiting=waiting),
        last_state=SimpleNamespace(terminated=terminated),
    )
    return SimpleNamespace(
        metadata=SimpleNamespace(name="payment-api", namespace="prod"),
        status=SimpleNamespace(container_statuses=[status]),
    )


def test_detects_crashloop():
    findings = analyze_pod(_mock_pod(reason="CrashLoopBackOff", restarts=4))
    assert len(findings) == 1
    assert findings[0]["severity"] == "CRITICAL"
    assert findings[0]["reason"] == "CrashLoopBackOff"


def test_detects_oomkilled():
    findings = analyze_pod(_mock_pod(oom=True, restarts=2))
    assert len(findings) == 1
    assert findings[0]["reason"] == "OOMKilled"
