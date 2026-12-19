# Tasks API - DevOps Project

A small REST API (FastAPI, ~130 lines) used to demonstrate an end-to-end DevOps pipeline:
Git workflow, CI/CD, Docker, Kubernetes, observability (metrics, logs, tracing) and security (SAST + DAST).

```
 Developer -> GitHub PR -> GitHub Actions: test -> SAST (Bandit) -> build -> Trivy -> deploy to kind -> DAST (ZAP) -> push to Docker Hub
                                                                                   |
 Client -> Kubernetes Service (NodePort) -> Pods (tasks-api) -> /metrics -> Prometheus -> Grafana
                                                |-> JSON logs (stdout)
                                                |-> OpenTelemetry spans -> Jaeger / console
```

## 1. Run locally (no Docker)
```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest -v
uvicorn app.main:app --reload --port 8000
```
Interactive docs: http://localhost:8000/docs

## 2. Docker
```bash
docker build -t YOUR_DOCKERHUB_USER/tasks-api:latest .
docker run -p 8000:8000 YOUR_DOCKERHUB_USER/tasks-api:latest
docker push YOUR_DOCKERHUB_USER/tasks-api:latest
```

## 3. Docker Compose (API + Prometheus + Grafana + Jaeger)
```bash
docker compose up --build
```
| Service | URL |
|---|---|
| API | http://localhost:8000 |
| Metrics | http://localhost:8000/metrics |
| Prometheus | http://localhost:9090 |
| Grafana (dashboard "Tasks API", no login) | http://localhost:3000 |
| Jaeger (traces, service `tasks-api`) | http://localhost:16686 |

## 4. Kubernetes (minikube or kind)
1. Edit `k8s/deployment.yaml`: replace `DOCKERHUB_USER` with your Docker Hub username (or use a local image, see below).
2. Deploy:
```bash
# minikube
minikube start
kubectl apply -f k8s/
kubectl rollout status deployment/tasks-api
minikube service tasks-api --url          # prints the URL
# or: kubectl port-forward svc/tasks-api 8000:8000

# kind with a locally built image
kind create cluster
docker build -t tasks-api:local .
kind load docker-image tasks-api:local
kubectl apply -f k8s/ && kubectl set image deployment/tasks-api tasks-api=tasks-api:local
kubectl port-forward svc/tasks-api 8000:8000
```
Useful: `kubectl get pods`, `kubectl logs -l app=tasks-api` (structured logs + trace spans).

## 5. API examples
```bash
curl localhost:8000/health
curl -X POST localhost:8000/tasks -H 'content-type: application/json' -d '{"title":"Learn DevOps"}'
curl localhost:8000/tasks
curl localhost:8000/tasks/1
curl -X PUT localhost:8000/tasks/1 -H 'content-type: application/json' -d '{"title":"Learn DevOps","done":true}'
curl -X DELETE localhost:8000/tasks/1
curl localhost:8000/metrics
```
| Method | Path | Description |
|---|---|---|
| GET | /health | liveness/readiness |
| GET | /metrics | Prometheus metrics |
| GET/POST | /tasks | list / create |
| GET/PUT/DELETE | /tasks/{id} | read / update / delete |

## 6. Observability
- **Metrics**: `http_requests_total{method,path,status}`, `http_request_duration_seconds` (histogram), `tasks_created_total`.
- **Logs**: one JSON line per request (`request_id`, `method`, `path`, `status`, `duration_ms`, `trace_id`) plus JSON error logs with stack traces.
- **Tracing**: OpenTelemetry auto-instruments each request and adds a custom span (`create-task-logic`). Spans go to the console and, if `OTEL_EXPORTER_OTLP_ENDPOINT` is set, to Jaeger. `trace_id` in logs lets you jump from a log line to its trace.

## 7. Security
- **SAST**: Bandit on every push/PR (`bandit -r app`), report uploaded as artifact `sast-report`.
- **Image scan**: Trivy fails the build on fixable CRITICAL vulnerabilities.
- **DAST**: OWASP ZAP baseline scan against the API deployed in a kind cluster (uses the OpenAPI spec), report uploaded as artifact `dast-report`.
- Hardening: non-root container, `allowPrivilegeEscalation: false`, resource limits, input validation (Pydantic).

## 8. CI/CD setup
Add repository secrets `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` (Docker Hub -> Account Settings -> Security -> New Access Token).
Pipeline (`.github/workflows/ci.yml`): `test` + `sast` -> `deploy-and-dast` (build, Trivy, kind deploy, ZAP) -> `publish` (main only).
