from fastapi import FastAPI

app = FastAPI(title="Congo Core API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
