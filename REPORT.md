# DevOps Project Report - Tasks API
**Name:** _your name_  |  **Repo:** _link_  |  **Image:** _Docker Hub link_

## 1. Architecture
Python/FastAPI REST service (in-memory task CRUD, 131 lines) packaged as a Docker image and run as a 2-replica Kubernetes
Deployment behind a NodePort Service. GitHub Actions builds, tests, scans and deploys every change. Prometheus scrapes
`/metrics`, Grafana visualises, Jaeger stores traces, and logs go to stdout as JSON.

## 2. Tools
| Area | Tool | Why |
|---|---|---|
| Language/API | Python, FastAPI, Pydantic | Small, fast, built-in validation and OpenAPI docs |
| VCS/Workflow | GitHub Issues, PRs, reviews | One issue and one PR per task |
| CI/CD | GitHub Actions | Native to GitHub, free for public repos |
| Container | Docker, Compose | Reproducible builds; Compose runs the full stack locally |
| Orchestration | Kubernetes (kind/minikube) | Replicas, probes, self-healing |
| Observability | prometheus-client, OpenTelemetry, Grafana, Jaeger | Industry standards |
| Security | Bandit (SAST), OWASP ZAP (DAST), Trivy | Cover code, running app and image |

## 3. CI/CD pipeline
`test` (pytest) and `sast` (Bandit) run in parallel. If both pass, `deploy-and-dast` builds the image, scans it with Trivy,
deploys it into an ephemeral kind cluster, waits for rollout and runs a ZAP baseline scan. On `main`, `publish` pushes the image
to Docker Hub tagged `latest` and with the commit SHA.

## 4. Observability
- Metrics: request count (by method/path/status), latency histogram, business counter. Dashboard: requests/s, p95 latency, errors, tasks created.
- Logs: structured JSON per request with `trace_id` for correlation; errors include stack traces.
- Tracing: OpenTelemetry auto spans + a custom span, exported to Jaeger.
_Insert screenshots: /metrics output, Grafana dashboard, Jaeger trace, sample log lines._

## 5. Security
- SAST: Bandit result - _no issues identified_ (insert report).
- DAST: ZAP baseline - _summarise findings, e.g. missing security headers, and what you would fix_ (insert report).
- Image scan with Trivy; non-root user; no secrets in code (Docker Hub credentials are GitHub secrets).

## 6. Kubernetes setup
Deployment (2 replicas, readiness/liveness probes on `/health`, CPU/memory requests and limits, non-root security context)
and NodePort Service (30080). Run on minikube/kind; ephemeral kind cluster also used in CI. _Insert `kubectl get pods,svc` screenshot._

## 7. Lessons learned
- Automating scans early catches issues before deployment; DAST needs a running target, so deploying to a throwaway cluster in CI works well.
- Using the route template (`/tasks/{task_id}`) as the metric label avoids high-cardinality metrics.
- Putting `trace_id` in logs connects the three observability pillars.
- Improvements: persistent database, Helm chart, security-header middleware, alerting rules, deployment to a cloud cluster (bonus).
