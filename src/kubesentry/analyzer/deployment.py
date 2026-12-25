from __future__ import annotations

from datetime import datetime, timedelta, timezone

from kubernetes.client import V1Deployment


def analyze_deployment(
    deployment: V1Deployment, *, now: datetime | None = None
) -> list[dict]:
    """Return availability and rollout findings for one deployment."""
    spec = deployment.spec
    status = deployment.status
    desired = spec.replicas if spec.replicas is not None else 1
    ready = (status.ready_replicas or 0) if status else 0
    available = (status.available_replicas or 0) if status else 0
    counts = {
        "namespace": deployment.metadata.namespace,
        "name": deployment.metadata.name,
        "desired_replicas": desired,
        "ready_replicas": ready,
        "available_replicas": available,
    }
    summary = f"{desired} desired, {ready} ready, {available} available."
    findings = []
    if desired == 0:
        return findings

    if available == 0:
        findings.append({
            **counts,
            "severity": "CRITICAL",
            "reason": "NoAvailableReplicas",
            "message": summary,
        })
    elif ready < desired or available < desired:
        findings.append({
            **counts,
            "severity": "WARNING",
            "reason": "ReplicaShortfall",
            "message": summary,
        })

    if spec.paused or status is None:
        return findings
    generation = deployment.metadata.generation
    if generation is not None and (status.observed_generation or 0) < generation:
        return findings

    for condition in status.conditions or []:
        if condition.type != "Progressing":
            continue
        deadline = spec.progress_deadline_seconds
        if deadline is None:
            deadline = 600
        current_time = now if now is not None else datetime.now(timezone.utc)
        last_update = condition.last_update_time
        overdue = (
            condition.status == "True"
            and condition.reason != "NewReplicaSetAvailable"
            and last_update is not None
            and current_time - last_update >= timedelta(seconds=deadline)
        )
        if condition.status == "False" or overdue:
            findings.append({
                **counts,
                "severity": "WARNING",
                "reason": "DeploymentRolloutStalled",
                "message": (
                    f"Rollout stopped progressing ({condition.reason or 'no reason reported'}). "
                    f"{summary}"
                ),
            })
        break

    return findings
