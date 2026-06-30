import time
import uuid
from typing import List, Dict, Any
from fastapi import FastAPI, Query, Request, Response
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST

app = FastAPI()

# Track app initialization time for uptime calculations
START_TIME = time.time()

# Prometheus Metric: Counter tracking total HTTP requests across any endpoint
REQUEST_COUNTER = Counter('http_requests_total', 'Total HTTP Requests')

# In-memory buffer to hold structured JSON logs securely
MAX_LOG_ENTRIES = 100
log_buffer: List[Dict[str, Any]] = []

def add_to_log_buffer(level: str, path: str, request_id: str):
    """Helper to append structured JSON objects to our tailing log array."""
    log_entry = {
        "level": level,
        "ts": time.time(),
        "path": path,
        "request_id": request_id
    }
    log_buffer.append(log_entry)
    # Maintain a rolling window to prevent infinite memory growth
    if len(log_buffer) > MAX_LOG_ENTRIES:
        log_buffer.pop(0)

# --- Request Counter & Log Interceptor Middleware ---
@app.middleware("http")
async def instrumentation_middleware(request: Request, call_next):
    # 1. Dynamically increment the Prometheus metric for ALL incoming routes
    REQUEST_COUNTER.inc()
    
    # 2. Extract or generate an X-Request-ID to trace the transaction
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    
    # 3. Log the request routing structurally
    add_to_log_buffer(
        level="INFO",
        path=request.url.path,
        request_id=request_id
    )
    
    response: Response = await call_next(request)
    return response

# --- Endpoints ---

@app.get("/work")
def do_work(n: int = Query(..., description="Units of work")):
    # Static assigned email address for validation
    return {
        "email": "24f2007837@ds.study.iitm.ac.in",
        "done": n
    }

@app.get("/metrics")
def get_metrics():
    # Return live Prometheus text format strings directly
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.get("/healthz")
def get_healthz():
    uptime = time.time() - START_TIME
    return {
        "status": "ok",
        "uptime_s": max(0.0, uptime)
    }

@app.get("/logs/tail")
def tail_logs(limit: int = Query(10, description="Number of logs to fetch")):
    # Slice the last N items out of our in-memory structured log array
    requested_limit = max(1, limit)
    return log_buffer[-requested_limit:]
