import json

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.agent import agent
from backend.analytics import analytics_store
from backend.schemas import AnalyticsResponse, ChatRequest, ChatResponse


class SafeJSONResponse(JSONResponse):
    def render(self, content: object) -> bytes:
        return json.dumps(
            content,
            ensure_ascii=True,
            allow_nan=False,
            indent=None,
            separators=(",", ":"),
        ).encode("utf-8")


app = FastAPI(
    title="Airport AI Helpdesk Assistant",
    version="0.1.0",
    default_response_class=SafeJSONResponse,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> dict:
    result = agent.run(req.question, preferred_language=req.language or "auto")
    analytics_store.record(result["category"], result["escalate"])
    return result


@app.get("/api/analytics", response_model=AnalyticsResponse)
def analytics() -> dict:
    return analytics_store.snapshot()
