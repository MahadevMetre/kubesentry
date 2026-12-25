import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from kubernetes import client
from kubernetes.client.exceptions import ApiException
from typer.testing import CliRunner

from kubesentry import cli
from kubesentry.analyzer.deployment import analyze_deployment

NOW = datetime(2026, 12, 25, tzinfo=timezone.utc)


def deployment(desired=3, ready=2, available=1, **status_options):
    return client.V1Deployment(
        metadata=client.V1ObjectMeta(name="example-api", namespace="staging", generation=3),
        spec=client.V1DeploymentSpec(
            replicas=desired,
            selector=client.V1LabelSelector(match_labels={"app": "api"}),
            template=client.V1PodTemplateSpec(),
            progress_deadline_seconds=120,
        ),
        status=client.V1DeploymentStatus(
            ready_replicas=ready,
            available_replicas=available,
            observed_generation=status_options.pop("observed_generation", 3),
            **status_options,
        ),
    )


@pytest.mark.parametrize(
    ("desired", "ready", "available", "reason", "severity"),
    [
        (3, 3, 3, None, None),
        (0, 0, 0, None, None),
        (3, 2, 1, "ReplicaShortfall", "WARNING"),
        (3, 3, 0, "NoAvailableReplicas", "CRITICAL"),
        (None, None, None, "NoAvailableReplicas", "CRITICAL"),
    ],
)
def test_replica_availability(desired, ready, available, reason, severity):
    findings = analyze_deployment(deployment(desired, ready, available))
    if reason is None:
        assert findings == []
        return
    assert len(findings) == 1
    finding = findings[0]
    assert finding["name"] == "example-api"
    assert finding["namespace"] == "staging"
    assert finding["reason"] == reason
    assert finding["severity"] == severity
    assert finding["desired_replicas"] == (desired if desired is not None else 1)
    assert finding["ready_replicas"] == (ready or 0)
    assert finding["available_replicas"] == (available or 0)


@pytest.mark.parametrize(
    ("status", "reason", "age", "paused", "generation", "stalled"),
    [
        ("False", "ProgressDeadlineExceeded", 0, False, 3, True),
        ("True", "ReplicaSetUpdated", 120, False, 3, True),
        ("True", "ReplicaSetUpdated", 119, False, 3, False),
        ("True", "NewReplicaSetAvailable", 300, False, 3, False),
        ("False", "ProgressDeadlineExceeded", 300, True, 3, False),
        ("False", "ProgressDeadlineExceeded", 300, False, 2, False),
    ],
)
def test_rollout_progress(status, reason, age, paused, generation, stalled):
    item = deployment(
        ready=3,
        available=3,
        observed_generation=generation,
        conditions=[client.V1DeploymentCondition(
            type="Progressing",
            status=status,
            reason=reason,
            last_update_time=NOW - timedelta(seconds=age),
        )],
    )
    item.spec.paused = paused
    findings = analyze_deployment(item, now=NOW)
    assert [finding["reason"] for finding in findings] == (
        ["DeploymentRolloutStalled"] if stalled else []
    )


@pytest.fixture
def clients(monkeypatch):
    pods = Mock(spec=client.CoreV1Api)
    pods.api_client = object()
    pods.list_namespaced_pod.return_value = SimpleNamespace(items=[])
    pods.list_pod_for_all_namespaces.return_value = SimpleNamespace(items=[])
    apps = Mock(spec=client.AppsV1Api)
    apps.list_namespaced_deployment.return_value = SimpleNamespace(items=[deployment()])
    apps.list_deployment_for_all_namespaces.return_value = SimpleNamespace(items=[deployment()])
    apps_factory = Mock(return_value=apps)
    monkeypatch.setattr(cli, "_load_kube_client", lambda: pods)
    monkeypatch.setattr(cli.client, "AppsV1Api", apps_factory)
    return pods, apps, apps_factory


def test_default_scan_does_not_require_deployment_access(clients):
    pods, _, apps_factory = clients
    result = CliRunner().invoke(cli.app, ["-o", "json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == []
    pods.list_namespaced_pod.assert_called_once_with(namespace="default")
    apps_factory.assert_not_called()


@pytest.mark.parametrize("all_namespaces", [False, True])
def test_deployment_scan_uses_requested_scope(clients, all_namespaces):
    pods, apps, apps_factory = clients
    scope = ["-A"] if all_namespaces else ["-n", "staging"]
    result = CliRunner().invoke(cli.app, ["--deployments", "-o", "json", *scope])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)[0]["reason"] == "ReplicaShortfall"
    apps_factory.assert_called_once_with(pods.api_client)
    if all_namespaces:
        apps.list_deployment_for_all_namespaces.assert_called_once_with()
        apps.list_namespaced_deployment.assert_not_called()
    else:
        apps.list_namespaced_deployment.assert_called_once_with(namespace="staging")
        apps.list_deployment_for_all_namespaces.assert_not_called()


def test_forbidden_deployment_list_warns_without_breaking_pod_output(clients):
    pods, apps, _ = clients
    waiting = client.V1ContainerStateWaiting(reason="CrashLoopBackOff")
    pod = SimpleNamespace(
        metadata=client.V1ObjectMeta(name="example-pod", namespace="default"),
        status=SimpleNamespace(container_statuses=[SimpleNamespace(
            state=client.V1ContainerState(waiting=waiting),
            last_state=None,
            name="api",
            restart_count=4,
        )]),
    )
    pods.list_namespaced_pod.return_value.items = [pod]
    apps.list_namespaced_deployment.side_effect = ApiException(status=403)
    result = CliRunner().invoke(cli.app, ["--deployments", "-o", "json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)[0]["reason"] == "CrashLoopBackOff"
    assert "missing permission to list apps/deployments" in result.stderr


def test_deployment_table_shows_replica_counts(clients):
    result = CliRunner().invoke(
        cli.app, ["--deployments"], env={"COLUMNS": "160"}
    )
    assert result.exit_code == 0, result.output
    assert "Deployment Diagnostics" in result.stdout
    assert "example-api" in result.stdout
    assert "3 desired, 2 ready, 1 available." in result.stdout
