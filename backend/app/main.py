from fastapi import FastAPI

app = FastAPI(
    title="ARTEX-X API",
    version="0.1.0",
    description="Local-first, authorization-gated cybersecurity assessment API.",
)


@app.get("/api/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "artex-x-api", "version": "0.1.0"}
