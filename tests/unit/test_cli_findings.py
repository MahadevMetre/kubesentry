"""Additional unit tests for analyze_pod finding rules.

These use fake pod objects only; no cluster or kubeconfig is required.
"""

from types import SimpleNamespace

from kubesentry.cli import analyze_pod


def _pod(waiting_reason=None, terminated_reason=None, restarts=0):
    waiting = (
        SimpleNamespace(reason=waiting_reason, message=f"{waiting_reason} example")
        if waiting_reason
        else None
    )
    terminated = (
        SimpleNamespace(reason=terminated_reason) if terminated_reason else None
    )
    status = SimpleNamespace(
        name="app",
        restart_count=restarts,
        state=SimpleNamespace(waiting=waiting),
        last_state=SimpleNamespace(terminated=terminated),
    )
    return SimpleNamespace(
        metadata=SimpleNamespace(name="example-pod", namespace="staging"),
        status=SimpleNamespace(container_statuses=[status]),
    )


def test_detects_image_pull_backoff():
    findings = analyze_pod(_pod(waiting_reason="ImagePullBackOff", restarts=1))
    assert len(findings) == 1
    assert findings[0]["severity"] == "CRITICAL"
    assert findings[0]["reason"] == "ImagePullBackOff"
    assert findings[0]["namespace"] == "staging"


def test_detects_create_container_config_error():
    findings = analyze_pod(
        _pod(waiting_reason="CreateContainerConfigError", restarts=0)
    )
    assert len(findings) == 1
    assert findings[0]["severity"] == "CRITICAL"
    assert findings[0]["reason"] == "CreateContainerConfigError"


def test_warns_on_high_restarts():
    findings = analyze_pod(_pod(restarts=3))
    assert len(findings) == 1
    assert findings[0]["severity"] == "WARNING"
    assert findings[0]["reason"] == "HighRestarts"
    assert findings[0]["restarts"] == 3


def test_healthy_pod_has_no_findings():
    assert analyze_pod(_pod(restarts=1)) == []


def test_pod_without_container_statuses_has_no_findings():
    pod = SimpleNamespace(
        metadata=SimpleNamespace(name="pending-pod", namespace="staging"),
        status=SimpleNamespace(container_statuses=None),
    )
    assert analyze_pod(pod) == []
