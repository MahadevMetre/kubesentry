from __future__ import annotations

import json
import typer
from kubernetes import client, config
from kubernetes.client.exceptions import ApiException
from kubernetes.config.config_exception import ConfigException
from rich.console import Console
from rich.table import Table

from kubesentry.analyzer.deployment import analyze_deployment

app = typer.Typer(help="Read-only Kubernetes diagnostics CLI.")
console = Console()


def _load_kube_client() -> client.CoreV1Api:
    try:
        config.load_kube_config()
    except ConfigException:
        config.load_incluster_config()
    return client.CoreV1Api()


def analyze_pod(pod) -> list[dict]:
    """Return read-only diagnostic findings for a single V1Pod object."""
    findings: list[dict] = []
    name = pod.metadata.name
    ns = pod.metadata.namespace
    statuses = (pod.status.container_statuses or []) if pod.status else []

    for st in statuses:
        state = st.state
        last_state = st.last_state

        if state and state.waiting and state.waiting.reason in {
            "CrashLoopBackOff",
            "ImagePullBackOff",
            "ErrImagePull",
            "CreateContainerConfigError",
        }:
            findings.append(
                {
                    "severity": "CRITICAL",
                    "namespace": ns,
                    "pod": name,
                    "container": st.name,
                    "reason": state.waiting.reason,
                    "restarts": st.restart_count,
                    "message": state.waiting.message or "Inspect pod events and logs.",
                }
            )
        elif (
            last_state
            and last_state.terminated
            and last_state.terminated.reason == "OOMKilled"
        ):
            findings.append(
                {
                    "severity": "CRITICAL",
                    "namespace": ns,
                    "pod": name,
                    "container": st.name,
                    "reason": "OOMKilled",
                    "restarts": st.restart_count,
                    "message": "Container was previously killed for exceeding memory limits.",
                }
            )
        elif st.restart_count >= 3:
            findings.append(
                {
                    "severity": "WARNING",
                    "namespace": ns,
                    "pod": name,
                    "container": st.name,
                    "reason": "HighRestarts",
                    "restarts": st.restart_count,
                    "message": f"Container restarted {st.restart_count} times.",
                }
            )
    return findings


@app.command()
def scan(
    namespace: str = typer.Option("default", "--namespace", "-n", help="Namespace to scan."),
    all_namespaces: bool = typer.Option(False, "--all-namespaces", "-A", help="Scan all namespaces."),
    deployments: bool = typer.Option(
        False, "--deployments", help="Include deployment availability and rollout checks."
    ),
    output: str = typer.Option("table", "--output", "-o", help="Output format: table or json."),
) -> None:
    """Run read-only pod and optional deployment health diagnostics."""
    v1 = _load_kube_client()
    pods = (
        v1.list_pod_for_all_namespaces().items
        if all_namespaces
        else v1.list_namespaced_pod(namespace=namespace).items
    )

    findings: list[dict] = []
    for pod in pods:
        findings.extend(analyze_pod(pod))

    deployment_findings = []
    if deployments:
        apps = client.AppsV1Api(v1.api_client)
        try:
            workloads = (
                apps.list_deployment_for_all_namespaces().items
                if all_namespaces
                else apps.list_namespaced_deployment(namespace=namespace).items
            )
        except ApiException as error:
            if error.status != 403:
                raise
            typer.echo(
                "Deployment checks skipped: missing permission to list apps/deployments.",
                err=True,
            )
        else:
            for deployment in workloads:
                deployment_findings.extend(analyze_deployment(deployment))

    if output.lower() == "json":
        typer.echo(json.dumps(findings + deployment_findings, indent=2))
        return

    if deployment_findings:
        _print_deployment_findings(deployment_findings)
    if not findings:
        console.print("[green]No pod issues detected. No cluster modifications performed.[/green]")
        return

    table = Table(title="KubeSentry Pod Diagnostics (Read-Only)")
    table.add_column("Severity", style="bold")
    table.add_column("Namespace")
    table.add_column("Pod")
    table.add_column("Container")
    table.add_column("Reason")
    table.add_column("Restarts", justify="right")
    table.add_column("Finding")

    for f in findings:
        color = "red" if f["severity"] == "CRITICAL" else "yellow"
        table.add_row(
            f"[{color}]{f['severity']}[/{color}]",
            f["namespace"],
            f["pod"],
            f["container"],
            f["reason"],
            str(f["restarts"]),
            f["message"],
        )

    console.print(table)
    console.print("[dim]No cluster modifications performed.[/dim]")


def _print_deployment_findings(findings: list[dict]) -> None:
    table = Table(title="KubeSentry Deployment Diagnostics (Read-Only)")
    for column in ("Severity", "Namespace", "Deployment", "Reason", "Finding"):
        table.add_column(column)
    for finding in findings:
        color = "red" if finding["severity"] == "CRITICAL" else "yellow"
        table.add_row(
            f"[{color}]{finding['severity']}[/{color}]",
            finding["namespace"],
            finding["name"],
            finding["reason"],
            finding["message"],
        )
    console.print(table)
