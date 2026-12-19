"""Tasks API: a small REST service with metrics, structured logs and tracing."""
import json
import logging
import os
import time
import uuid

from fastapi import FastAPI, HTTPException, Request, Response
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field


# ---------- Logging: one JSON object per line ----------
class JsonFormatter(logging.Formatter):
    def format(self, record):
        data = {"ts": self.formatTime(record), "level": record.levelname, "msg": record.getMessage()}
        data.update(getattr(record, "extra_fields", {}))
        if record.exc_info:
            data["exception"] = self.formatException(record.exc_info)
        return json.dumps(data)


handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
log = logging.getLogger("tasks-api")
log.addHandler(handler)
log.setLevel(logging.INFO)
log.propagate = False

# ---------- Tracing: OpenTelemetry (console and/or OTLP -> Jaeger) ----------
provider = TracerProvider(resource=Resource.create({"service.name": "tasks-api"}))
if os.getenv("TRACE_CONSOLE", "true") == "true":
    provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer("tasks-api")

# ---------- Metrics: Prometheus ----------
REQUESTS = Counter("http_requests_total", "Total HTTP requests", ["method", "path", "status"])
LATENCY = Histogram("http_request_duration_seconds", "Request latency in seconds", ["method", "path"])
TASKS_CREATED = Counter("tasks_created_total", "Tasks created")

app = FastAPI(title="Tasks API", version="1.0.0")
db: dict[int, dict] = {}
counter = {"next_id": 1}


class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    done: bool = False


@app.middleware("http")
async def observe(request: Request, call_next):
    start = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    except Exception:
        log.exception("unhandled error", extra={"extra_fields": {"path": request.url.path}})
        raise
    finally:
        route = request.scope.get("route")
        path = route.path if route else request.url.path
        elapsed = time.perf_counter() - start
        REQUESTS.labels(request.method, path, status).inc()
        LATENCY.labels(request.method, path).observe(elapsed)
        ctx = trace.get_current_span().get_span_context()
        log.info("request", extra={"extra_fields": {
            "request_id": str(uuid.uuid4()), "method": request.method, "path": request.url.path,
            "status": status, "duration_ms": round(elapsed * 1000, 2),
            "trace_id": format(ctx.trace_id, "032x") if ctx.is_valid else None}})


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    return {"status": "ready"}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/tasks")
def list_tasks():
    return list(db.values())


@app.post("/tasks", status_code=201)
def create_task(task: TaskIn):
    with tracer.start_as_current_span("create-task-logic"):  # custom child span
        task_id = counter["next_id"]
        counter["next_id"] += 1
        db[task_id] = {"id": task_id, **task.model_dump()}
        TASKS_CREATED.inc()
        return db[task_id]


@app.get("/tasks/{task_id}")
def get_task(task_id: int):
    if task_id not in db:
        raise HTTPException(404, "Task not found")
    return db[task_id]


@app.put("/tasks/{task_id}")
def update_task(task_id: int, task: TaskIn):
    if task_id not in db:
        raise HTTPException(404, "Task not found")
    db[task_id] = {"id": task_id, **task.model_dump()}
    return db[task_id]


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int):
    if db.pop(task_id, None) is None:
        raise HTTPException(404, "Task not found")


FastAPIInstrumentor.instrument_app(app)
