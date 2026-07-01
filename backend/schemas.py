from pydantic import BaseModel, Field
from typing import Dict, List, Optional


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    language: Optional[str] = Field(default="auto", description="auto, en, or zh")


class RetrievedItem(BaseModel):
    title: str
    category: str
    content: str
    score: float


class ChatResponse(BaseModel):
    answer: str
    language: str
    category: str
    confidence: float
    escalate: bool
    escalation_reason: Optional[str] = None
    retrieval_source: str
    retrieved_context: List[RetrievedItem]
    agent_trace: List[str]


class AnalyticsResponse(BaseModel):
    total_enquiries: int
    category_counts: Dict[str, int]
    escalation_count: int
