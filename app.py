"""
app.py
------
Realtime Source Code Analyzer — FastAPI Application
====================================================
Main entry point for the inference service.

Endpoints:
  GET  /          — Root info
  GET  /health    — Health check
  POST /analyze   — Code analysis (main inference endpoint)

Run locally:
  uvicorn app:app --reload --host 0.0.0.0 --port 8000

Swagger UI:
  http://localhost:8000/docs

Author: ScholarX ML Internship Project
"""

import logging
import time
from datetime import datetime

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from analyzer import analyze_code, SUPPORTED_LANGUAGES
from validator import CodeAnalysisRequest, CodeAnalysisResponse, HealthResponse
from prometheus_fastapi_instrumentator import Instrumentator


# ─────────────────────────────────────────────
# LOGGING SETUP
# ─────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(),                         # console
        logging.FileHandler("logs.txt", encoding="utf-8"),  # file
    ],
)
logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# APP INITIALIZATION
# ─────────────────────────────────────────────

app = FastAPI(
    title="Realtime Source Code Analyzer",
    description=(
        "## 🔍 ML-powered Source Code Quality Analyzer\n\n"
        "An inference service that accepts source code and returns a quality score, "
        "detected issues, and actionable improvement suggestions.\n\n"
        "**ScholarX ML Engineer Internship — Task 2: Package a Model Inference Service**"
    ),
    version="1.0.0",
    contact={
        "name"  : "ScholarX Technologies",
        "url"   : "https://www.scholarx.digital",
        "email" : "scholarx4@gmail.com",
    },
    license_info={
        "name": "MIT",
    },
)

# ─────────────────────────────────────────────
# MONITORING SETUP
# ─────────────────────────────────────────────

Instrumentator().instrument(app).expose(app, endpoint="/metrics")


# ─────────────────────────────────────────────
# MIDDLEWARE — Request Timing
# ─────────────────────────────────────────────

@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log every incoming request with method, path, and response time."""
    start = time.time()
    response = await call_next(request)
    duration = round((time.time() - start) * 1000, 2)  # ms
    logger.info(
        "REQUEST  %s %s → %d  (%.2f ms)",
        request.method, request.url.path, response.status_code, duration
    )
    return response


# ─────────────────────────────────────────────
# CUSTOM EXCEPTION HANDLERS
# ─────────────────────────────────────────────

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Return a clean 422 error for invalid request bodies."""
    errors = [
        {"field": ".".join(str(e) for e in err["loc"]), "message": err["msg"]}
        for err in exc.errors()
    ]
    logger.warning("Validation error on %s: %s", request.url.path, errors)
    return JSONResponse(
        status_code=422,
        content={
            "status" : "error",
            "detail" : "Request validation failed.",
            "errors" : errors,
        },
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    """Catch-all handler for unexpected server errors."""
    logger.error("Unexpected error on %s: %s", request.url.path, str(exc), exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "status"  : "error",
            "detail"  : "Internal server error. Please try again later.",
            "message" : str(exc),
        },
    )


# ─────────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────────

@app.get(
    "/",
    summary="Service Info",
    tags=["Info"],
)
async def root():
    """
    Returns basic information about the inference service.
    Use **/docs** to explore the full API interactively.
    """
    return {
        "service"           : "Realtime Source Code Analyzer",
        "version"           : "1.0.0",
        "status"            : "running",
        "timestamp"         : datetime.utcnow().isoformat() + "Z",
        "docs"              : "/docs",
        "health"            : "/health",
        "analyze_endpoint"  : "POST /analyze",
        "supported_languages": sorted(SUPPORTED_LANGUAGES),
    }


# ──────────────────────────────────────

@app.get(
    "/health",
    response_model=HealthResponse,
    summary="Health Check",
    tags=["Info"],
)
async def health_check():
    """
    Health check endpoint for monitoring and uptime services.
    Returns **200 OK** when the service is healthy.
    """
    logger.info("Health check called.")
    return HealthResponse(
        status          = "healthy",
        service         = "Realtime Source Code Analyzer",
        version         = "1.0.0",
        supported_langs = sorted(SUPPORTED_LANGUAGES),
    )


# ──────────────────────────────────────

@app.post(
    "/analyze",
    response_model=CodeAnalysisResponse,
    summary="Analyze Source Code",
    tags=["Analysis"],
    responses={
        200: {"description": "Analysis completed successfully."},
        422: {"description": "Invalid request body — validation failed."},
        500: {"description": "Internal server error."},
    },
)
async def analyze(request: CodeAnalysisRequest):
    """
    ## 🔬 Main Inference Endpoint

    Submit source code and receive a detailed quality analysis report.

    ### Request Body
    ```json
    {
        "language": "python",
        "code": "def add(a,b): return a+b",
        "context": "optional description"
    }
    ```

    ### Supported Languages
    `python`, `javascript`, `java`, `cpp`, `c`

    ### Response
    Returns a JSON report containing:
    - **score** — Quality score out of 10.0
    - **issues** — List of detected code problems
    - **suggestions** — Actionable improvement tips
    - **metadata** — Function count, complexity info
    """
    logger.info(
        "Analysis request received | language=%s | code_length=%d",
        request.language, len(request.code)
    )

    # Run the analysis engine
    result = analyze_code(code=request.code, language=request.language)

    logger.info(
        "Analysis complete | score=%.2f | issues=%d",
        result["score"], len(result["issues"])
    )

    return CodeAnalysisResponse(**result)


# ─────────────────────────────────────────────
# ENTRY POINT (local dev)
# ─────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
