# GitHub workflow plan (Issues -> branches -> PRs -> reviews)

Create these issues (one per task), each with its own branch `feature/<name>` and its own PR
that says `Closes #N`. Merge only after CI is green and a review is done.

| # | Issue | Branch | Files |
|---|-------|--------|-------|
| 1 | Implement REST API (CRUD for tasks) + tests | feature/api | app/main.py, tests/ |
| 2 | Add observability: metrics, JSON logs, tracing | feature/observability | app/main.py |
| 3 | Containerize with Docker + docker-compose | feature/docker | Dockerfile, docker-compose.yml |
| 4 | CI pipeline: build and test | feature/ci | .github/workflows/ci.yml |
| 5 | Security: SAST (Bandit) + DAST (ZAP) + Trivy | feature/security | .github/workflows/ci.yml |
| 6 | Kubernetes manifests | feature/k8s | k8s/ |
| 7 | Prometheus + Grafana + Jaeger dashboards | feature/dashboards | monitoring/ |
| 8 | README and final report | feature/docs | README.md, REPORT.md |

## Create the issues quickly (GitHub CLI)
```bash
gh issue create -t "Implement REST API (CRUD) + tests" -b "Tasks CRUD, validation, pytest tests"
gh issue create -t "Add observability" -b "Prometheus metrics, JSON logs, OpenTelemetry tracing"
gh issue create -t "Containerize with Docker/Compose" -b "Dockerfile, non-root user, compose stack"
gh issue create -t "CI pipeline" -b "GitHub Actions: build and test"
gh issue create -t "Security scans" -b "SAST Bandit, DAST ZAP, Trivy"
gh issue create -t "Kubernetes deployment" -b "Deployment + Service, probes, resources"
gh issue create -t "Dashboards" -b "Prometheus, Grafana, Jaeger"
gh issue create -t "Docs and report" -b "README and 1-2 page final report"
```

## Branch + PR example
```bash
git checkout -b feature/api
git add app tests && git commit -m "feat: tasks CRUD API with tests"
git push -u origin feature/api
gh pr create --fill --body "Closes #1"
```

## Peer review tips (you are graded on the feedback you give)
Be specific, constructive and respectful. Good structure for a comment:
1. What works well ("Nice use of a non-root user in the Dockerfile").
2. One concrete suggestion with a reason ("Consider pinning the base image tag to avoid surprise
   upgrades; `python:3.12-slim` could change").
3. A question to understand intent ("Why 2 replicas instead of 1?").
Check: tests included? secrets hard-coded? resource limits? clear README? meaningful commit messages?
Use "Review changes -> Comment / Request changes / Approve" on the PR's Files tab.
